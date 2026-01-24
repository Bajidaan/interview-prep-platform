/**
 * WebSocket client for real-time communication
 */

const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

type MessageHandler = (data: unknown) => void;

export class WebSocketClient {
    private ws: WebSocket | null = null;
    private url: string;
    private handlers: Map<string, MessageHandler[]> = new Map();
    private reconnectAttempts = 0;
    private maxReconnectAttempts = 5;

    constructor(endpoint: string) {
        this.url = `${WS_BASE_URL}${endpoint}`;
    }

    connect(): Promise<void> {
        return new Promise((resolve, reject) => {
            this.ws = new WebSocket(this.url);

            this.ws.onopen = () => {
                this.reconnectAttempts = 0;
                resolve();
            };

            this.ws.onerror = (error) => {
                reject(error);
            };

            this.ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                const type = data.type as string;
                const handlers = this.handlers.get(type) || [];
                handlers.forEach((handler) => handler(data));
            };

            this.ws.onclose = () => {
                if (this.reconnectAttempts < this.maxReconnectAttempts) {
                    this.reconnectAttempts++;
                    setTimeout(() => this.connect(), 1000 * this.reconnectAttempts);
                }
            };
        });
    }

    on(type: string, handler: MessageHandler): void {
        const handlers = this.handlers.get(type) || [];
        handlers.push(handler);
        this.handlers.set(type, handlers);
    }

    off(type: string, handler: MessageHandler): void {
        const handlers = this.handlers.get(type) || [];
        const index = handlers.indexOf(handler);
        if (index > -1) {
            handlers.splice(index, 1);
        }
    }

    send(type: string, data: unknown): void {
        if (this.ws?.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify({ type, ...data }));
        }
    }

    disconnect(): void {
        this.maxReconnectAttempts = 0;
        this.ws?.close();
        this.ws = null;
    }
}
