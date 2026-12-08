
import { BookOpen } from "lucide-react";

function SourceCard({ article, law, content }) {
  return (
    <div className="source-card">

      <div className="source-title">
        <BookOpen size={18} />

        <strong>{article}</strong>
      </div>

      <p>{law}</p>

      <p>{content}</p>

    </div>
  );
}

export default SourceCard;

