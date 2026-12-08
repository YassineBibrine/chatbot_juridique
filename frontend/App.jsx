
i
import { useState } from 'react'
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
  ShieldCheck,
  Briefcase,
  Clock,
  Wallet,
  Bot,
  ChevronLeft
} from 'lucide-react'

import './App.css'

const topics = [
  {
    title: 'عقود الشغل',
    description: 'أنواع العقود وشروط العمل',
    icon: FileText,
    question: 'ما هي أنواع عقود الشغل في المغرب؟'
  },
  {
    title: 'الأجور والتعويضات',
    description: 'الأجر والتعويضات المستحقة',
    icon: Wallet,
    question: 'ما هي حقوق الأجير المتعلقة بالأجر؟'
  },
  {
    title: 'مدة العمل',
    description: 'ساعات العمل والراحة والعطل',
    icon: Clock,
    question: 'ما هي مدة العمل القانونية في المغرب؟'
  },
  {
    title: 'إنهاء عقد الشغل',
    description: 'الفصل والاستقالة والتعويض',
    icon: Briefcase,
    question: 'ما هي شروط إنهاء عقد الشغل؟'
  }
]

function App() {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [loading, setLoading] = useState(false)

  const suggestions = [
    'ما هي حقوق الأجير في المغرب؟',
    'كيف يتم حساب الساعات الإضافية؟',
    'ما هي شروط الفصل من العمل؟'
  ]

  // إرسال السؤال إلى Backend
  const sendMessage = async (text = question) => {
    const userQuestion = text.trim()

    if (!userQuestion || loading) return

    setMessages((previous) => [
      ...previous,
      { text: userQuestion, sender: 'user' }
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
        { text: answer, sender: 'bot' }
      ])
    } catch (error) {
      console.error('Backend connection error:', error)

      setMessages((previous) => [
        ...previous,
        {
          text: 'تعذر الاتصال بالخادم. يرجى التأكد من تشغيل خادم FastAPI.',
          sender: 'bot'
        }
      ])
    } finally {
      setLoading(false)
    }
  }

  // إرسال السؤال باستعمال Enter
  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      sendMessage()
    }
  }

  // إنشاء محادثة جديدة
  const newChat = () => {
    setMessages([])
    setQuestion('')
  }

  return (
    <div className="app-container" dir="rtl">

      {/* القائمة الجانبية */}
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

          {/* معلومات قانونية */}
          <div className="sidebar-info">
            <ShieldCheck size={22} />

            <div>
              <strong>معلومات قانونية</strong>
              <p>
                افهم حقوقك وواجباتك المهنية بطريقة واضحة.
              </p>
            </div>
          </div>

          {/* أسفل القائمة */}
          <div className="sidebar-footer">

            <div className="sidebar-setting">
              <Settings size={19} />
              <span>الإعدادات</span>
            </div>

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

      {/* المحتوى الرئيسي */}
      <main className="main-content">

        {/* الشريط العلوي */}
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
              <small>منصة قانوني</small>
            </div>

          </div>

          <div className="topbar-status">
            <span className="online-dot"></span>
            <span>المساعد متاح</span>
          </div>

        </header>

        {/* محتوى الصفحة */}
        <section className="page-content">

          {messages.length === 0 ? (

            /* الصفحة الرئيسية */
            <div className="welcome-page">

              {/* بطاقة الترحيب */}
              <div className="welcome-banner">

                <div className="welcome-banner-content">

                  <span className="welcome-label">
                    <Sparkles size={15} />
                    مساعدك القانوني الذكي
                  </span>

                  <h1>
                    مرحباً بك في <span>قانوني</span>
                  </h1>

                  <p>
                    منصتك لفهم قانون الشغل المغربي.
                    اطرح سؤالك واكتشف المعلومات المتعلقة
                    بحقوقك وواجباتك المهنية.
                  </p>

                  <button
                    className="banner-button"
                    onClick={() =>
                      document.getElementById('question-input')?.focus()
                    }
                  >
                    اطرح سؤالك الآن
                    <ChevronLeft size={18} />
                  </button>

                </div>

                <div className="welcome-banner-icon">
                  <Scale size={82} strokeWidth={1.3} />
                </div>

              </div>

              {/* بطاقات المعلومات */}
              <div className="info-cards">

                <div className="info-card">
                  <div className="info-card-icon">
                    <BookOpen size={22} />
                  </div>

                  <div>
                    <strong>معلومات قانونية</strong>
                    <span>مواضيع منظمة وواضحة</span>
                  </div>
                </div>

                <div className="info-card">
                  <div className="info-card-icon">
                    <MessageSquare size={22} />
                  </div>

                  <div>
                    <strong>محادثة ذكية</strong>
                    <span>اطرح أسئلتك باللغة العربية</span>
                  </div>
                </div>

                <div className="info-card">
                  <div className="info-card-icon">
                    <ShieldCheck size={22} />
                  </div>

                  <div>
                    <strong>مساعدة قانونية</strong>
                    <span>فهم الحقوق والواجبات</span>
                  </div>
                </div>

              </div>

              {/* المواضيع القانونية */}
              <div className="topics-section">

                <div className="section-heading">

                  <div>
                    <h2>استكشف المواضيع القانونية</h2>
                    <p>اختر موضوعاً لبدء محادثتك</p>
                  </div>

                  <div className="section-heading-icon">
                    <BookOpen size={19} />
                  </div>

                </div>

                <div className="topics-grid">

                  {topics.map((topic) => {
                    const TopicIcon = topic.icon

                    return (
                      <button
                        className="topic-card"
                        key={topic.title}
                        onClick={() => sendMessage(topic.question)}
                      >

                        <div className="topic-card-top">

                          <div className="topic-icon">
                            <TopicIcon size={23} />
                          </div>

                          <ChevronLeft
                            size={17}
                            className="topic-arrow"
                          />

                        </div>

                        <h3>{topic.title}</h3>
                        <p>{topic.description}</p>

                      </button>
                    )
                  })}

                </div>
              </div>

              {/* الأسئلة المقترحة */}
              <div className="suggestions-section">

                <div className="suggestions-heading">
                  <Sparkles size={18} />
                  <h2>أسئلة يمكنك طرحها</h2>
                </div>

                <div className="suggestions-list">

                  {suggestions.map((suggestion) => (
                    <button
                      key={suggestion}
                      className="suggestion-item"
                      onClick={() => sendMessage(suggestion)}
                    >
                      <span>{suggestion}</span>
                      <ChevronLeft size={17} />
                    </button>
                  ))}

                </div>
              </div>

            </div>

          ) : (

            /* واجهة المحادثة */
            <div className="conversation">

              <div className="conversation-title">

                <div className="conversation-title-icon">
                  <MessageSquare size={20} />
                </div>

                <div>
                  <h2>المحادثة القانونية</h2>
                  <p>اطرح أسئلتك حول قانون الشغل المغربي</p>
                </div>

              </div>

              <div className="messages">

                {messages.map((message, index) => (

                  <div
                    className={`message-row ${message.sender}`}
                    key={index}
                  >

                    <div className={`message-avatar ${message.sender}`}>
                      {message.sender === 'user'
                        ? <User size={19} />
                        : <Bot size={20} />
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

                {/* مؤشر التحميل */}
                {loading && (

                  <div className="message-row bot">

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

              </div>

            </div>

          )}

        </section>

        {/* شريط إرسال الأسئلة */}
        <footer className="composer-area">

          <div className="composer">

            <textarea
              id="question-input"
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
