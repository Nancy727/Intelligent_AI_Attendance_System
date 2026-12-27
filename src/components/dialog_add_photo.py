import hashlib
import io

import streamlit as st
from PIL import Image

MAX_PHOTOS = 10
MAX_FILE_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = ["jpg", "jpeg", "png", "webp"]


def _digest(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def append_image_bytes(data: bytes, label: str) -> bool:
    """Validate and append one image to the pending attendance gallery."""
    images = st.session_state.setdefault("attendance_images", [])
    if len(images) >= MAX_PHOTOS:
        st.warning(f"You can add up to {MAX_PHOTOS} photos.")
        return False

    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        img = img.convert("RGB")
    except Exception:
        st.error(f"{label} is not a valid image file.")
        return False

    images.append(img)
    return True


@st.dialog("Capture or upload photos")
def add_photos_dialog():
    st.write("Add classroom photos to scan for attendance.")
    images = st.session_state.setdefault("attendance_images", [])
    st.caption(f"{len(images)} / {MAX_PHOTOS} photos added")

    if "photo_tab" not in st.session_state:
        st.session_state.photo_tab = "camera"

    t1, t2 = st.columns(2)
    with t1:
        type_camera = "primary" if st.session_state.photo_tab == "camera" else "tertiary"
        if st.button("Camera", type=type_camera, width="stretch"):
            st.session_state.photo_tab = "camera"
    with t2:
        type_upload = "primary" if st.session_state.photo_tab == "upload" else "tertiary"
        if st.button("Upload photos", type=type_upload, width="stretch"):
            st.session_state.photo_tab = "upload"

    if st.session_state.photo_tab == "camera":
        st.caption(
            "Allow camera access in your browser when asked. Good lighting and a "
            "front-facing group view help face detection."
        )
        cam_photo = st.camera_input("Take a snapshot", key="dialog_cam")
        if cam_photo is not None:
            data = cam_photo.getvalue()
            signature = _digest(data)
            # The camera widget keeps its value across reruns; add each capture once.
            if st.session_state.get("_last_camera_signature") != signature:
                st.session_state["_last_camera_signature"] = signature
                if append_image_bytes(data, "Snapshot"):
                    st.toast("Photo captured")

    if st.session_state.photo_tab == "upload":
        uploaded_files = st.file_uploader(
            "Choose image files",
            type=ALLOWED_TYPES,
            accept_multiple_files=True,
            key="dialog_upload",
        )
        if uploaded_files:
            processed = st.session_state.setdefault("_processed_upload_ids", set())
            added = 0
            for uploaded in uploaded_files:
                data = uploaded.getvalue()
                file_id = _digest(data)
                if file_id in processed:
                    continue
                processed.add(file_id)
                if len(data) > MAX_FILE_BYTES:
                    st.warning(f"{uploaded.name} is larger than 10 MB and was skipped.")
                    continue
                if append_image_bytes(data, uploaded.name):
                    added += 1
            if added:
                st.toast(f"Added {added} photo(s)")

    st.divider()
    if st.button("Done", type="primary", width="stretch", key="photos_done"):
        st.rerun()
