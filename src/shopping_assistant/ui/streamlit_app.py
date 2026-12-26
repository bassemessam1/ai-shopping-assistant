import base64
import os

import httpx
import streamlit as st

from shopping_assistant.ui.api_client import AmbiguousCustomer, lookup_customer, post_chat

IMAGE_PROMPT = "I uploaded a product image. Please analyze it and find similar products in the store."
API_ERROR = "The assistant is unavailable right now. Please try again in a moment."

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(page_title="AI Shopping Assistant", page_icon="🛒", layout="wide")

st.title("🛒 AI Shopping Assistant")
st.caption("Tell me what you want — I'll search, rate, and order the best match for you.")


# ---------------------------------------------------------------------------
# Helpers: the UI never touches the database or the agent, only the API
# ---------------------------------------------------------------------------
def ask_api(image: dict | None = None) -> str:
    """Send the conversation to the API and return the assistant's reply."""
    # The UI keeps extra keys (e.g. image_name) in its messages; the API only wants role + content.
    messages = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    reply = post_chat(
        messages,
        st.session_state.customer_id,
        st.session_state.customer_name,
        image_b64=image["b64"] if image else None,
        image_ext=image["ext"] if image else None,
    )
    return reply.replace("`", "")


# ---------------------------------------------------------------------------
# Customer login — must identify before using the assistant
# ---------------------------------------------------------------------------
@st.dialog("Welcome! Who's shopping today?", dismissible=False)
def login_dialog():
    with st.form("login_form", border=False):
        name = st.text_input("Your name", placeholder="e.g. John Doe")
        submitted = st.form_submit_button("Continue", use_container_width=True)

    if submitted:
        try:
            match = lookup_customer(name) if name.strip() else None
        except AmbiguousCustomer:
            st.error("More than one customer has that name. Please contact support.")
        except httpx.HTTPError:
            st.error("The service is unavailable. Please try again in a moment.")
        else:
            if match:
                st.session_state.customer_id = match["customer_id"]
                st.session_state.customer_name = match["customer_name"]
                st.rerun()
            else:
                st.error("We couldn't find a customer with that name. Please check the spelling.")


if "customer_id" not in st.session_state:
    login_dialog()
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

# ---------------------------------------------------------------------------
# Sidebar — shop by image
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"Signed in as **{st.session_state.customer_name}**")
    if st.button("Switch customer", use_container_width=True):
        st.session_state.clear()
        st.rerun()
    st.divider()

    st.header("Shop by Image")
    st.caption("Upload a photo of a product and I'll find similar items in our store.")

    uploaded_file = st.file_uploader(
        "Upload product image", type=["jpg", "jpeg", "png", "webp"]
    )

    if uploaded_file:
        st.image(uploaded_file, use_container_width=True)

    if uploaded_file and st.button("Find similar products", use_container_width=True):
        ext = os.path.splitext(uploaded_file.name)[1].lower().lstrip(".") or "jpg"
        # Send the image bytes to the API; the API container has its own filesystem.
        st.session_state.pending_image = {
            "b64": base64.b64encode(uploaded_file.getvalue()).decode(),
            "ext": ext,
        }
        st.session_state.messages.append(
            {"role": "user", "content": IMAGE_PROMPT, "image_name": uploaded_file.name}
        )
        st.rerun()

# ---------------------------------------------------------------------------
# Chat state
# ---------------------------------------------------------------------------

# Render history — show a friendlier label for image-search messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("image_name"):
            st.markdown(f"Searching by image: **{msg['image_name']}**")
        else:
            st.markdown(msg["content"].replace("$", r"\$"))

# ---------------------------------------------------------------------------
# Run the agent if there's an unprocessed image message
# ---------------------------------------------------------------------------
if (
    st.session_state.messages
    and st.session_state.messages[-1]["role"] == "user"
    and "pending_image" in st.session_state
):
    pending = st.session_state.pop("pending_image")
    with st.chat_message("assistant"):
        with st.spinner("Analyzing image and searching…"):
            try:
                response = ask_api(pending)
            except httpx.HTTPError:
                response = None
        if response is None:
            st.session_state.messages.pop()  # drop the unanswered message so the user can retry
            st.error(API_ERROR)
        else:
            st.markdown(response.replace("$", r"\$"))
    if response is not None:
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()

# ---------------------------------------------------------------------------
# Text input
# ---------------------------------------------------------------------------
if prompt := st.chat_input("e.g. I want organic honey under $15 with 4+ rating"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                response = ask_api()
            except httpx.HTTPError:
                response = None
        if response is None:
            st.session_state.messages.pop()  # drop the unanswered message so the user can retry
            st.error(API_ERROR)
        else:
            st.markdown(response.replace("$", r"\$"))

    if response is not None:
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()