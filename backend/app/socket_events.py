"""
WebSocket event handlers for real-time notifications.
"""

from flask_socketio import join_room, leave_room, emit
from app.extensions import socketio


@socketio.on("connect")
def handle_connect():
    """Triggered when a WebSocket client connects."""
    pass


@socketio.on("join")
def handle_join(data):
    """
    Allow authenticated user client to join their private user room.
    data payload format: {"user_id": 123}
    """
    if isinstance(data, dict) and "user_id" in data:
        user_id = data.get("user_id")
        room_name = f"user_{user_id}"
        join_room(room_name)
        emit("joined", {"room": room_name, "message": "Subscribed to real-time notification push."})


@socketio.on("leave")
def handle_leave(data):
    """Allow user client to leave their private user room."""
    if isinstance(data, dict) and "user_id" in data:
        user_id = data.get("user_id")
        room_name = f"user_{user_id}"
        leave_room(room_name)
        emit("left", {"room": room_name})
