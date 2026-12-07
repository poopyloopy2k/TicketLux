import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { notificationApi } from '../api'
import { useAuth } from './AuthContext'
import type { Notification } from '../types'

interface ToastItem { id: number; title: string; message: string; kind: string }
interface NotificationContextValue {
  unread: number
  notifications: Notification[]
  toasts: ToastItem[]
  refresh: () => Promise<void>
  markRead: (id: number) => Promise<void>
  markAllRead: () => Promise<void>
  dismissToast: (id: number) => void
}
const NotificationContext = createContext<NotificationContextValue | null>(null)

export function NotificationProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const [notifications, setNotifications] = useState<Notification[]>([])
  const [toasts, setToasts] = useState<ToastItem[]>([])
  const knownIds = useRef<Set<number> | null>(null)

  const refresh = useCallback(async () => {
    if (!user) {
      setNotifications([]); setToasts([]); knownIds.current = null
      return
    }
    try {
      const rows = await notificationApi.list()
      const currentIds = new Set(rows.map((item) => item.id))
      if (knownIds.current) {
        const fresh = rows.filter((item) => !knownIds.current!.has(item.id))
        if (fresh.length) setToasts((previous) => [
          ...fresh.slice(0, 3).map((item) => ({ id: item.id, title: item.title, message: item.message, kind: item.kind })),
          ...previous,
        ].slice(0, 4))
      }
      knownIds.current = currentIds
      setNotifications(rows)
    } catch {
      // При кратковременной недоступности сервиса следующий polling повторит запрос.
    }
  }, [user])

  useEffect(() => {
    if (!user) {
      setNotifications([]); setToasts([]); knownIds.current = null
      return
    }
    void refresh()
    const timer = window.setInterval(() => { void refresh() }, 5000)
    return () => window.clearInterval(timer)
  }, [user, refresh])

  const markRead = useCallback(async (id: number) => {
    await notificationApi.read(id)
    setNotifications((items) => items.map((item) => item.id === id ? { ...item, is_read: true } : item))
  }, [])
  const markAllRead = useCallback(async () => {
    await notificationApi.readAll()
    setNotifications((items) => items.map((item) => ({ ...item, is_read: true })))
  }, [])
  const dismissToast = useCallback((id: number) => {
    setToasts((items) => items.filter((item) => item.id !== id))
    void markRead(id).catch(() => undefined)
  }, [markRead])

  const value = useMemo(() => ({
    unread: notifications.filter((item) => !item.is_read).length,
    notifications, toasts, refresh, markRead, markAllRead, dismissToast,
  }), [notifications, toasts, refresh, markRead, markAllRead, dismissToast])

  return (
    <NotificationContext.Provider value={value}>
      {children}
      <div className="fixed bottom-5 right-5 z-[80] flex w-[min(390px,calc(100vw-2rem))] flex-col gap-3" aria-live="polite">
        {toasts.map((toast) => (
          <div key={toast.id} className="rounded-2xl border border-black/5 bg-white p-4 shadow-2xl ring-1 ring-black/5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <div className="text-xs font-extrabold text-brand">TICKETLUX · УВЕДОМЛЕНИЕ</div>
                <div className="mt-1 text-sm font-bold text-ink">{toast.title}</div>
                <p className="mt-1 text-xs leading-5 text-muted">{toast.message}</p>
              </div>
              <button onClick={() => dismissToast(toast.id)} className="shrink-0 text-lg leading-none text-muted hover:text-ink" aria-label="Закрыть уведомление">×</button>
            </div>
          </div>
        ))}
      </div>
    </NotificationContext.Provider>
  )
}

export function useNotifications() {
  const value = useContext(NotificationContext)
  if (!value) throw new Error('useNotifications должен использоваться внутри NotificationProvider')
  return value
}
