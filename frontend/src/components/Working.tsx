import { useEffect, useRef } from 'react';
import type { ReactNode } from 'react';

/** Shown while the AI works, which can take up to a minute. */
export default function Working({ title, children }: { title: string; children: ReactNode }) {
    const heading = useRef<HTMLHeadingElement>(null);
    useEffect(() => heading.current?.focus(), []);
    return (
        <div className="mx-auto max-w-lg py-16 sm:py-24">
            <div className="h-1 overflow-hidden rounded-full bg-paper-deep">
                <div className="h-full w-1/3 animate-working rounded-full bg-pine" />
            </div>
            <h1 ref={heading} tabIndex={-1} className="mt-8 text-2xl outline-none">
                {title}
            </h1>
            <div className="mt-2 space-y-4 text-ink-soft">{children}</div>
        </div>
    );
}
