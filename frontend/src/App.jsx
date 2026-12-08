
import { useState, useEffect, useRef } from 'react'
import { sendMessage as sendToBackend } from './services/chatService'

import {
  Scale,
  Plus,
  MessageSquare,
  Settings,
  Send,
  BookOpen,
  History,
  Menu,
  FileText,
  Sparkles,
  User,
  Bot,
  ChevronLeft
} from 'lucide-react'

import './App.css'

const suggestions = [
  'ما هي حقوق الأجير في المغرب؟',
  'كيف يتم حساب الساعات الإضافية؟',
  'ما هي شروط إنهاء عقد الشغل؟'
]

function App() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [loading, setLoading] = useState(false)

  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth'
    })
  }, [messages, loading])

  // Envoyer une question au backend FastAPI
  const sendMessage = async (text = question) => {
    const userQuestion = text.trim()

    if (!userQuestion || loading) return

    setMessages((previous) => [
      ...previous,
      {
        text: userQuestion,
        sender: 'user'
      }
    ])

    setQuestion('')
    setLoading(true)

    try {
      const result = await sendToBackend(userQuestion)

      const answer =
        typeof result === 'string'
          ? result
          : result?.response ||
            result?.answer ||
            'لم يتم العثور على إجابة.'

      setMessages((previous) => [
        ...previous,
        {
          text: answer,
          sender: 'bot'
        }
      ])

    } catch (error) {
      console.error('Backend connection error:', error)

      setMessages((previous) => [
        ...previous,
        {
          text: 'تعذر الاتصال بالخادم. يرجى التأكد من تشغيل FastAPI.',
          sender: 'bot'
        }
      ])

    } finally {
      setLoading(false)
    }
  }

  // Envoyer avec la touche Entrée
  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      sendMessage()
    }
  }

  // Nouvelle conversation
  const newChat = () => {
    setMessages([])
    setQuestion('')
  }

  return (
    <div className="app-container" dir="rtl">

      {/* SIDEBAR */}
      {sidebarOpen && (
        <aside className="sidebar">

          <div className="sidebar-brand">
            <div className="brand-icon">
              <Scale size={27} />
            </div>

            <div className="brand-text">
              <h2>قانوني</h2>
              <span>المساعد القانوني المغربي</span>
            </div>
          </div>

          <button
            className="new-chat-btn"
            onClick={newChat}
          >
            <Plus size={19} />
            <span>محادثة جديدة</span>
          </button>

          <div className="sidebar-section">

            <span className="sidebar-label">
              القائمة الرئيسية
            </span>

            <div className="sidebar-nav">

              <button
                className="nav-item active"
                onClick={newChat}
              >
                <MessageSquare size={19} />
                <span>المساعد القانوني</span>
              </button>

              <div className="nav-item">
                <BookOpen size={19} />
                <span>قانون الشغل</span>
              </div>

              <div className="nav-item">
                <FileText size={19} />
                <span>المراجع القانونية</span>
              </div>

              <div className="nav-item">
                <History size={19} />
                <span>سجل المحادثات</span>
              </div>

            </div>
          </div>

          <div className="sidebar-footer">

            <button className="sidebar-setting">
              <Settings size={19} />
              <span>الإعدادات</span>
            </button>

            <div className="profile">

              <div className="profile-avatar">
                <User size={19} />
              </div>

              <div className="profile-text">
                <strong>المستخدم</strong>
                <span>حساب شخصي</span>
              </div>

            </div>

          </div>

        </aside>
      )}

      {/* MAIN CONTENT */}
      <main className="main-content">

        {/* HEADER */}
        <header className="topbar">

          <div className="topbar-start">

            <button
              className="menu-button"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              aria-label="القائمة"
            >
              <Menu size={21} />
            </button>

            <div className="page-heading">
              <span>المساعد القانوني</span>
              <small>مرحباً بك في منصة قانوني</small>
            </div>

          </div>

          <div className="topbar-status">
            <span className="online-dot"></span>
            <span>المساعد متاح</span>
          </div>

        </header>

        {/* PAGE CONTENT */}
        <section className="page-content">

          {messages.length === 0 ? (

            /* WELCOME SCREEN */
            <div className="welcome-page">

              <div className="welcome-icon">
                <Scale size={35} />
              </div>

              <h1>
                مرحباً بك في <span>قانوني</span>
              </h1>

              <p className="welcome-description">
                مساعدك القانوني المغربي لفهم قانون الشغل.
                اطرح سؤالك واكتشف المعلومات المتعلقة بحقوقك
                وواجباتك المهنية.
              </p>

              <div className="suggestions-section">

                <div className="suggestions-heading">
                  <Sparkles size={18} />
                  <h2>أسئلة مقترحة</h2>
                </div>

                <div className="suggestions-list">

                  {suggestions.map((suggestion, index) => (

                    <button
                      key={index}
                      className="suggestion-item"
                      onClick={() => sendMessage(suggestion)}
                      disabled={loading}
                    >
                      <span>{suggestion}</span>
                      <ChevronLeft size={18} />
                    </button>

                  ))}

                </div>

              </div>

            </div>

          ) : (

            /* CHAT CONVERSATION */
            <div className="conversation">

              {messages.map((message, index) => (

                <div
                  className={`message-row ${message.sender}`}
                  key={index}
                  dir="rtl"
                >

                  <div className={`message-avatar ${message.sender}`}>
                    {message.sender === 'user'
                      ? <User size={19} />
                      : <Scale size={20} />
                    }
                  </div>

                  <div className="message-body">

                    <strong>
                      {message.sender === 'user'
                        ? 'أنت'
                        : 'قانوني'
                      }
                    </strong>

                    <div
                      className="message-bubble"
                      dir="auto"
                    >
                      {message.text}
                    </div>

                  </div>

                </div>

              ))}

              {loading && (

                <div className="message-row bot" dir="rtl">

                  <div className="message-avatar bot">
                    <Bot size={20} />
                  </div>

                  <div className="message-body">
                    <strong>قانوني</strong>

                    <div className="message-bubble loading-text">
                      جاري إعداد الإجابة...
                    </div>
                  </div>

                </div>

              )}

              <div ref={messagesEndRef} />

            </div>

          )}

        </section>

        {/* CHAT INPUT */}
        <footer className="composer-area">

          <div className="composer">

            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="اكتب سؤالك القانوني هنا..."
              rows={1}
              dir="auto"
              disabled={loading}
            />

            <button
              className="send-button"
              onClick={() => sendMessage()}
              disabled={!question.trim() || loading}
              aria-label="إرسال السؤال"
            >
              <Send size={18} />
              <span>إرسال</span>
            </button>

          </div>

        </footer>

      </main>

    </div>
  )
}

export default App
