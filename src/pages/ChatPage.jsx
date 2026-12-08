
import { useState } from "react";

import Header from "../components/Header";
import Sidebar from "../components/Sidebar";
import ChatMessage from "../components/ChatMessage";
import ChatInput from "../components/ChatInput";
import SourceCard from "../components/SourceCard";

import { sendMessage } from "../services/chatService";

function ChatPage() {

  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {

    if (!question.trim() || loading) return;

    const userQuestion = question;

    setMessages((prev) => [
      ...prev,
      {
        message: userQuestion,
        sender: "user"
      }
    ]);

    setQuestion("");
    setLoading(true);

    try {

      const data = await sendMessage(userQuestion);

      setMessages((prev) => [
        ...prev,
        {
          message: data.answer,
          sender: "bot",
          sources: data.sources || []
        }
      ]);

    } catch (error) {

      setMessages((prev) => [
        ...prev,
        {
          message: "Erreur : impossible de contacter le serveur.",
          sender: "bot"
        }
      ]);

    } finally {

      setLoading(false);

    }
  };

  return (

    <div className="app-layout">

      <Sidebar />

      <div className="main-content">

        <Header />

        <main className="chat-container">

          <div className="welcome">
            <h1>Bienvenue sur LegalBot</h1>

            <p>
              Votre assistant intelligent spécialisé
              dans le droit du travail marocain.
            </p>
          </div>

          <div className="messages">

            {messages.map((msg, index) => (

              <div key={index}>

                <ChatMessage
                  message={msg.message}
                  sender={msg.sender}
                />

                {msg.sources?.map((source, i) => (

                  <SourceCard
                    key={i}
                    article={source.article}
                    law={source.law}
                    content={source.content}
                  />

                ))}

              </div>

            ))}

            {loading && (
              <p className="loading">
                Recherche dans le Code du travail...
              </p>
            )}

          </div>

          <ChatInput
            value={question}
            onChange={setQuestion}
            onSend={handleSend}
            loading={loading}
          />

        </main>

      </div>

    </div>

  );
}

export default ChatPage;

