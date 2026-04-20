from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Optional

import streamlit as st
from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from config import validate_config  # noqa: E402
from hotkey_listener import create_hotkey_listener  # noqa: E402
from screen_capture import capture_screen, image_to_base64  # noqa: E402
from state import WorkflowState  # noqa: E402
from workflow import run_workflow_parallel  # noqa: E402


class HotkeyWorkflowService:
    """Background service to trigger workflow on global hotkey."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._listener = None
        self._processing = False
        self._running = False
        self.latest_state: Optional[WorkflowState] = None
        self.latest_image: Optional[Image.Image] = None
        self.last_error: Optional[str] = None
        self.run_count = 0

    def _on_hotkey(self) -> None:
        with self._lock:
            if self._processing:
                return
            self._processing = True

        try:
            screenshot = capture_screen()
            if screenshot is None:
                with self._lock:
                    self.last_error = "Failed to capture screenshot from hotkey trigger."
                return

            image_b64 = image_to_base64(screenshot)
            if not image_b64:
                with self._lock:
                    self.last_error = "Failed to convert screenshot to base64."
                return

            state = WorkflowState(image_base64=image_b64)
            state = run_workflow_parallel(state)

            with self._lock:
                self.latest_image = screenshot
                self.latest_state = state
                self.last_error = None
                self.run_count += 1
        except Exception as exc:
            with self._lock:
                self.last_error = f"Hotkey workflow error: {exc}"
        finally:
            with self._lock:
                self._processing = False

    def start(self) -> None:
        if self._running:
            return
        self._listener = create_hotkey_listener(self._on_hotkey)
        self._listener.start()
        self._running = True

    def stop(self) -> None:
        if not self._running or self._listener is None:
            return
        self._listener.stop()
        self._running = False

    def status(self) -> dict:
        with self._lock:
            return {
                "running": self._running,
                "processing": self._processing,
                "last_error": self.last_error,
                "run_count": self.run_count,
                "has_state": self.latest_state is not None,
            }

    def snapshot(self) -> tuple[Optional[Image.Image], Optional[WorkflowState], Optional[str]]:
        with self._lock:
            return self.latest_image, self.latest_state, self.last_error


@st.cache_resource
def get_hotkey_service() -> HotkeyWorkflowService:
    return HotkeyWorkflowService()


def _show_text_block(title: str, content: str | None) -> None:
    st.subheader(title)
    if not content:
        st.info("No output produced.")
        return
    st.text_area(
        label=f"{title} Output",
        value=content,
        height=240,
        disabled=True,
        label_visibility="collapsed",
    )


def _render_routing(state: WorkflowState) -> None:
    st.subheader("Routing Decisions")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Vegetation", "ON" if state.route_vegetation else "OFF")
    c2.metric("Meta", "ON" if state.route_meta else "OFF")
    c3.metric("Climate", "ON" if state.route_climate else "OFF")
    c4.metric("Architecture", "ON" if state.route_architecture else "OFF")
    c5.metric("Search", "ON" if state.route_search else "OFF")


def main() -> None:
    st.set_page_config(page_title="GeoGuessr Agent Dashboard", layout="wide")

    st.title("GeoGuessr Agent Dashboard")
    st.caption("Run the multi-agent flow and inspect every agent output in one place.")

    with st.sidebar:
        st.header("Run Settings")
        st.write("Use upload mode or hotkey mode (CTRL+SHIFT+Y).")
        config_ok = validate_config()
        st.success("Config valid") if config_ok else st.error("Config invalid")

        st.divider()
        st.subheader("Hotkey Mode")
        service = get_hotkey_service()
        status = service.status()

        c1, c2 = st.columns(2)
        if c1.button("Start Listener", use_container_width=True):
            service.start()
            st.rerun()
        if c2.button("Stop Listener", use_container_width=True):
            service.stop()
            st.rerun()

        st.write(f"Listener: {'Running' if status['running'] else 'Stopped'}")
        st.write(f"Runs captured: {status['run_count']}")
        if status["processing"]:
            st.info("Hotkey workflow currently running...")
        if status["last_error"]:
            st.error(status["last_error"])

        st.button("Refresh Hotkey Results", use_container_width=True)

    # Hotkey results take precedence if available.
    hotkey_image, hotkey_state, hotkey_error = get_hotkey_service().snapshot()
    if hotkey_state is not None:
        st.session_state["last_state"] = hotkey_state
    if hotkey_error:
        st.session_state["hotkey_error"] = hotkey_error

    st.header("Manual Upload Mode")
    uploaded = st.file_uploader(
        "Upload GeoGuessr screenshot",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=False,
    )

    if uploaded:
        image = Image.open(uploaded).convert("RGB")
        st.image(image, caption="Input Screenshot", use_container_width=True)

        if st.button("Run Agent Workflow", type="primary", use_container_width=True):
            image_b64 = image_to_base64(image)
            if not image_b64:
                st.error("Failed to convert image for processing.")
                return

            state = WorkflowState(image_base64=image_b64)
            with st.spinner("Running vision + specialist + synthesis agents..."):
                state = run_workflow_parallel(state)

            st.session_state["last_state"] = state

    if hotkey_image is not None:
        st.divider()
        st.subheader("Last Hotkey Capture")
        st.image(hotkey_image, caption="Captured via CTRL+SHIFT+Y", use_container_width=True)

    if st.session_state.get("hotkey_error"):
        st.error(st.session_state["hotkey_error"])

    state: WorkflowState | None = st.session_state.get("last_state")
    if not state:
        st.info("Run the workflow to see agent outputs.")
        return

    st.divider()
    st.header("Final Result")
    if state.result_json:
        st.json(state.result_json)
    else:
        st.warning("Synthesizer did not return parsed JSON.")

    _render_routing(state)

    tab_titles = [
        "Vision",
        "Vegetation",
        "Meta",
        "Climate",
        "Architecture",
        "Search",
        "Synthesizer",
        "Errors",
    ]
    tabs = st.tabs(tab_titles)

    with tabs[0]:
        _show_text_block("Vision Agent", state.vision_analysis)
    with tabs[1]:
        _show_text_block("Vegetation Agent", state.vegetation_analysis)
    with tabs[2]:
        _show_text_block("Meta Agent", state.meta_analysis)
    with tabs[3]:
        _show_text_block("Climate Agent", state.climate_analysis)
    with tabs[4]:
        _show_text_block("Architecture Agent", state.architecture_analysis)
    with tabs[5]:
        _show_text_block("Search Agent", state.search_analysis)
    with tabs[6]:
        _show_text_block("Synthesizer Agent", state.final_synthesis)
    with tabs[7]:
        st.subheader("Errors")
        if state.error_messages:
            for err in state.error_messages:
                st.error(err)
        else:
            st.success("No errors reported.")


if __name__ == "__main__":
    main()
