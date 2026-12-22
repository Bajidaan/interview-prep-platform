import { AlertCircle, Info } from 'lucide-react';
import type { ReactNode } from 'react';

interface Props {
    kind?: 'error' | 'notice';
    children: ReactNode;
}

/** An error or a notice, placed next to what it is about. */
export default function Message({ kind = 'error', children }: Props) {
    const isError = kind === 'error';
    const Icon = isError ? AlertCircle : Info;
    return (
        <div
            role={isError ? 'alert' : 'status'}
            className={`flex gap-2.5 rounded-lg px-4 py-3 ${
                isError ? 'bg-danger-soft text-danger' : 'bg-notice-soft text-notice'
            }`}
        >
            <Icon aria-hidden className="mt-0.5 h-5 w-5 shrink-0" />
            <div className="min-w-0">{children}</div>
        </div>
    );
}
