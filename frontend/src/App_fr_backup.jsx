
import { sendMessage as sendToBackend } from './services/chatService'
import { useState } from 'react'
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
  Bot
} from 'lucide-react'

import './App.css'

function App() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [loading, setLoading] = useState(false)

  const suggestions = [
    "ما هي حقوق الأجير في المغرب؟",
    "ما هي مدة العمل القانونية؟",
    "كيف يتم حساب الساعات الإضافية؟",
    "ما هي شروط الفصل من العمل؟"
  ]

  const sendMessage = async (text = question) => {
    if (!text.trim() || loading) return

    setMessages(prev => [
      ...prev,
      { text, sender: 'user' }
    ])

    setQuestion('')
    setLoading(true)

    try {
      const answer = await sendToBackend(text)

      setMessages(prev => [
        ...prev,
        { text: answer, sender: 'bot' }
      ])
    } catch (error) {
      setMessages(prev => [
        ...prev,
        {
          text: 'تعذر الاتصال بالخادم. يرجى التأكد من تشغيل FastAPI.',
          sender: 'bot'
        }
      ])
    } finally {
      setLoading(false)
    }
  }

  const newConversation = () => {
    setMessages([])
    setQuestion('')
  }

  return (
    <div className="app-container" dir="rtl">

      <aside className={`sidebar ${sidebarOpen ? '' : 'closed'}`}>
        <div className="sidebar-header">
          <div className="brand">
            <div className="brand-icon">
              <Scale size={23} />
            </div>
            <div>
              <h2>Qanouni</h2>
              <span>المساعد القانوني الذكي</span>
            </div>
          </div>

          <button className="icon-button" onClick={() => setSidebarOpen(false)}>
            <Menu size={20} />
          </button>
        </div>

        <button className="new-chat" onClick={newConversation}>
          <Plus size={19} />
          محادثة جديدة
        </button>

        <div className="sidebar-section">
          <p className="section-label">القائمة الرئيسية</p>

          <div className="nav-item active">
            <MessageSquare size={18} />
            <span>المساعد القانوني</span>
          </div>

          <div className="nav-item">
            <BookOpen size={18} />
            <span>مدونة الشغل</span>
          </div>

          <div className="nav-item">
            <History size={18} />
            <span>سجل المحادثات</span>
          </div>

          <div className="nav-item">
            <FileText size={18} />
            <span>الوثائق القانونية</span>
          </div>
        </div>

        <div className="sidebar-bottom">
          <div className="nav-item">
            <Settings size={18} />
            <span>الإعدادات</span>
          </div>

          <div className="profile">
            <div className="avatar">U</div>
            <div>
              <strong>المستخدم</strong>
              <span>الحساب الشخصي</span>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content">

        <header className="topbar">
          <div className="topbar-left">
            {!sidebarOpen && (
              <button className="icon-button" onClick={() => setSidebarOpen(true)}>
                <Menu size={21} />
              </button>
            )}
            <span>المساعد القانوني</span>
          </div>

          <div className="topbar-right">
            <span className="status-dot"></span>
            <span>المساعد متاح</span>
          </div>
        </header>

        <div className="chat-area">

          {messages.length === 0 ? (
            <div className="welcome">

              <div className="welcome-icon">
                <Scale size={35} />
              </div>

              <span className="welcome-tag">
                <Sparkles size={15} />
                الذكاء الاصطناعي القانوني
              </span>

              <h1>
                مرحباً بك في مساعدك القانوني
                <br />
                <span>في قانون الشغل المغربي</span>
              </h1>

              <p className="welcome-description">
                اطرح أسئلتك حول مدونة الشغل المغربية.
                احصل على أجوبة واضحة مدعومة بالمراجع القانونية.
              </p>

              <div className="suggestions">
                <h3>كيف يمكنني مساعدتك؟</h3>

                <div className="suggestion-grid">
                  {suggestions.map((item, index) => (
                    <button
                      className="suggestion-card"
                      key={index}
                      onClick={() => sendMessage(item)}
                    >
                      <div className="suggestion-icon">
                        <FileText size={19} />
                      </div>
                      <span>{item}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="messages">
              {messages.map((message, index) => (
                <div className="message" key={index}>
                  <div className={`message-avatar ${message.sender}`}>
                    {message.sender === 'user'
                      ? <User size={19} />
                      : <Bot size={19} />}
                  </div>

                  <div className="message-content">
                    <strong>
                      {message.sender === 'user' ? 'أنت' : 'قانوني'}
                    </strong>
                    <p dir="auto">{message.text}</p>
                  </div>
                </div>
              ))}
              {loading && <p>جاري إعداد الإجابة...</p>}
            </div>
          )}

          <div className="input-section">
            <div className="input-box">
              <textarea
                dir="auto"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    sendMessage()
                  }
                }}
                placeholder="اكتب سؤالك القانوني هنا..."
                rows="1"
              />

              <button
                className="send-button"
                onClick={() => sendMessage()}
                disabled={!question.trim() || loading}
                aria-label="إرسال"
              >
                <Send size={19} />
              </button>
            </div>

            <p className="input-note">
              تستند الإجابات إلى النصوص القانونية المتاحة.
              يرجى دائماً التحقق من المراجع الرسمية.
            </p>
          </div>

        </div>
      </main>
    </div>
  )
}

export default App
