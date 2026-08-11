import { useEffect, useRef } from 'react';
import { io } from 'socket.io-client';

const SOCKET_URL = import.meta.env.VITE_API_BASE_URL?.replace('/api', '') || 'http://localhost:5000';

export function useSocket(user, onNewNotification) {
  const socketRef = useRef(null);

  useEffect(() => {
    if (!user || !user.id) {
      if (socketRef.current) {
        socketRef.current.disconnect();
        socketRef.current = null;
      }
      return;
    }

    const socket = io(SOCKET_URL, {
      transports: ['websocket', 'polling'],
      reconnection: true,
      reconnectionAttempts: 5,
    });

    socketRef.current = socket;

    socket.on('connect', () => {
      socket.emit('join', { user_id: user.id });
    });

    socket.on('new_notification', (data) => {
      if (onNewNotification) {
        onNewNotification(data);
      }
    });

    return () => {
      if (socketRef.current) {
        socketRef.current.emit('leave', { user_id: user.id });
        socketRef.current.disconnect();
        socketRef.current = null;
      }
    };
  }, [user?.id, onNewNotification]);

  return socketRef.current;
}
