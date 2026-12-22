import { Link } from 'react-router-dom';
import Working from './Working';

export default function ScoringWait() {
    return (
        <Working title="Reading your answers">
            <p>
                Scoring usually takes less than a minute. You can leave this page; the result will
                be waiting in your interviews.
            </p>
            <p>
                <Link to="/" className="link">
                    Back to your interviews
                </Link>
            </p>
        </Working>
    );
}
