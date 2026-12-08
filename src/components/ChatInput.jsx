
import { Send } from "lucide-react";

function ChatInput({ value, onChange, onSend, loading }) {
  return (
    <div className="chat-input">

      <input
        type="text"
        placeholder="Posez votre question juridique..."
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter") onSend();
        }}
        disabled={loading}
      />

      <button onClick={onSend} disabled={loading}>
        <Send size={20} />
      </button>

    </div>
  );
}

export default ChatInput;

