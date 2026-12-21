/**
 * Answers that have not reached the server yet, kept in this browser so that a lost
 * connection, a crash or an expired session never loses what someone wrote.
 */

const PREFIX = 'draft:';

/** Answer text by question id */
export type Drafts = Record<string, string>;

export function readDrafts(interviewId: string): Drafts {
    try {
        return JSON.parse(localStorage.getItem(PREFIX + interviewId) ?? '{}');
    } catch {
        return {};
    }
}

export function writeDrafts(interviewId: string, drafts: Drafts): void {
    try {
        if (Object.keys(drafts).length === 0) localStorage.removeItem(PREFIX + interviewId);
        else localStorage.setItem(PREFIX + interviewId, JSON.stringify(drafts));
    } catch {
        // Storage is full or blocked. Answers are still saved to the server.
    }
}

export function clearDrafts(): void {
    Object.keys(localStorage)
        .filter((key) => key.startsWith(PREFIX))
        .forEach((key) => localStorage.removeItem(key));
}
