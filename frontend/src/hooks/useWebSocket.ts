/**
 * WebSocket connection hook
 */

import { useEffect, useRef, useCallback } from 'react';
import { WebSocketClient } from '../api/websocket';

interface UseWebSocketOptions {
    onMessage?: (type: string, data: unknown) => void;
    autoConnect?: boolean;
}

export function useWebSocket(endpoint: string, options: UseWebSocketOptions = {}) {
    const { onMessage, autoConnect = true } = options;
    const clientRef = useRef<WebSocketClient | null>(null);

    useEffect(() => {
        if (autoConnect) {
            clientRef.current = new WebSocketClient(endpoint);
            clientRef.current.connect();
        }

        return () => {
            clientRef.current?.disconnect();
        };
    }, [endpoint, autoConnect]);

    useEffect(() => {
        if (onMessage && clientRef.current) {
            // Register a catch-all handler
            const handler = (data: unknown) => {
                const { type, ...rest } = data as { type: string };
                onMessage(type, rest);
            };
            clientRef.current.on('*', handler);

            return () => {
                clientRef.current?.off('*', handler);
            };
        }
    }, [onMessage]);

    const send = useCallback((type: string, data: unknown) => {
        clientRef.current?.send(type, data);
    }, []);

    const connect = useCallback(() => {
        clientRef.current?.connect();
    }, []);

    const disconnect = useCallback(() => {
        clientRef.current?.disconnect();
    }, []);

    return { send, connect, disconnect };
}
