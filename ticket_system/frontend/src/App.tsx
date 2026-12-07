import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { NotificationProvider } from './auth/NotificationContext'
import { Header } from './components/Header'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { AccountPage } from './pages/AccountPage'
import { EventPage } from './pages/EventPage'

function AppShell() {
  return (
    <>
      <Header />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/account" element={<AccountPage />} />
        <Route path="/events/:eventId" element={<EventPage />} />
        <Route path="*" element={<main className="container-shell py-24 text-center"><h1 className="section-title">Страница не найдена</h1><a href="/" className="mt-4 inline-block text-brand">На главную</a></main>} />
      </Routes>
      <footer className="border-t border-black/[0.05] bg-white py-8">
        <div className="container-shell flex flex-wrap items-center justify-between gap-3 text-xs text-muted">
          <span>© 2026 TicketLux. События, которые объединяют.</span>
          <span>Микросервисная платформа поиска и бронирования билетов</span>
        </div>
      </footer>
    </>
  )
}

export default function App() {
  return <BrowserRouter><AuthProvider><NotificationProvider><AppShell /></NotificationProvider></AuthProvider></BrowserRouter>
}
