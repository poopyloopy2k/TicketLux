import { Bell, CalendarDays, CheckCheck, LogIn, LogOut, Ticket, UserRound } from 'lucide-react'
import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { useNotifications } from '../auth/NotificationContext'

export function Header() {
  const { user, signOut } = useAuth()
  const { unread, notifications, markRead, markAllRead } = useNotifications()
  const [open, setOpen] = useState(false)
  async function openNotification(id: number, bookingId: number | null) {
    try { await markRead(id) } catch { /* polling обновит состояние при следующем запросе */ }
    setOpen(false)
    if (bookingId) window.location.href = '/account'
  }
  return (
    <header className="sticky top-0 z-30 border-b border-black/5 bg-white/90 backdrop-blur-xl">
      <div className="container-shell flex h-[76px] items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="grid h-10 w-10 place-items-center rounded-2xl bg-brand text-white shadow-lg shadow-brand/25"><Ticket size={21} strokeWidth={2.5} /></span>
          <span className="text-[21px] font-extrabold tracking-tight text-ink">ticket<span className="text-brand">lux</span></span>
        </Link>
        <nav className="hidden items-center gap-8 md:flex">
          <NavLink to="/" className={({ isActive }) => `nav-link ${isActive ? 'text-brand' : ''}`}>Афиша</NavLink>
          <a href="/#recommendations" className="nav-link">Подборки</a>
          <a href="/#events" className="nav-link">Мероприятия</a>
        </nav>
        <div className="flex items-center gap-2">
          {user ? <>
            <div className="relative">
              <button onClick={() => setOpen((v) => !v)} className="icon-button relative" aria-label={`Уведомления, непрочитанных: ${unread}`} aria-expanded={open}>
                <Bell size={19} />
                {unread > 0 && <span className="absolute -right-1 -top-1 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-red-500 px-1 text-[9px] font-extrabold text-white">{unread > 99 ? '99+' : unread}</span>}
              </button>
              {open && <div className="absolute right-0 top-12 z-50 w-[min(360px,calc(100vw-2rem))] rounded-2xl border border-black/5 bg-white p-4 shadow-2xl">
                <div className="flex items-center justify-between"><b className="text-sm text-ink">Уведомления</b>{unread > 0 && <button onClick={() => void markAllRead()} className="flex items-center gap-1 text-[10px] font-bold text-brand"><CheckCheck size={13}/> Прочитать все</button>}</div>
                <div className="mt-3 max-h-[360px] space-y-2 overflow-y-auto">
                  {notifications.slice(0, 8).map((item) => <button key={item.id} onClick={() => void openNotification(item.id, item.booking_id)} className={`block w-full rounded-xl p-3 text-left ${item.is_read ? 'bg-surface' : 'bg-brand/5'}`}>
                    <div className="flex items-center justify-between gap-2"><b className="text-xs text-ink">{item.title}</b>{!item.is_read && <i className="h-2 w-2 rounded-full bg-brand"/>}</div>
                    <p className="mt-1 line-clamp-2 text-[11px] leading-5 text-muted">{item.message}</p>
                  </button>)}
                  {!notifications.length && <p className="py-5 text-center text-xs text-muted">Новых уведомлений нет</p>}
                </div>
                <Link to="/account" onClick={() => setOpen(false)} className="mt-3 block border-t border-black/5 pt-3 text-center text-xs font-bold text-brand">Все уведомления</Link>
              </div>}
            </div>
            <Link to="/account" className="hidden items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold text-ink hover:bg-surface sm:flex"><UserRound size={17} /> {user.full_name.split(' ')[0]}</Link>
            <button onClick={signOut} className="icon-button" aria-label="Выйти"><LogOut size={18} /></button>
          </> : <>
            <Link to="/login" className="btn-primary !px-4 !py-2.5 text-sm"><LogIn size={16} /> Войти</Link>
            <Link to="/account" className="icon-button sm:hidden" aria-label="Личный кабинет"><CalendarDays size={18} /></Link>
          </>}
        </div>
      </div>
    </header>
  )
}
