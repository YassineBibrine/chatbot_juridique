function ChatMessage({ message, sender }) {
  return (
    <div className={`message ${sender}`}>

      <div className="message-content">
        {message}
      </div>

    </div>
  );
}

export default ChatMessage;
