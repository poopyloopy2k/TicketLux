import { useEffect, useState, type FormEvent } from 'react'
import { AlertCircle, CheckCircle2, Clock3, CreditCard, LockKeyhole, X } from 'lucide-react'
import { bookingApi } from '../api'
import type { Booking } from '../types'

interface Props {
  booking: Booking
  open: boolean
  onClose: () => void
  onSuccess: (booking: Booking) => void
  onCancel?: () => void
}

const money = (value: number) => `${value.toLocaleString('ru-RU')} ₽`

export function PaymentModal({ booking, open, onClose, onSuccess, onCancel }: Props) {
  const [seconds, setSeconds] = useState(booking.seconds_left)
  const [card, setCard] = useState('')
  const [holder, setHolder] = useState('')
  const [expiry, setExpiry] = useState('')
  const [cvc, setCvc] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [paid, setPaid] = useState(false)
  const [cancelling, setCancelling] = useState(false)

  useEffect(() => {
    setSeconds(booking.seconds_left)
    if (!open) return
    const timer = window.setInterval(() => setSeconds((value) => Math.max(0, value - 1)), 1000)
    return () => window.clearInterval(timer)
  }, [booking.id, booking.seconds_left, open])

  if (!open) return null

  const formatTime = (value: number) => `${String(Math.floor(value / 60)).padStart(2, '0')}:${String(value % 60).padStart(2, '0')}`

  function formatCard(value: string) {
    const digits = value.replace(/\D/g, '').slice(0, 19)
    setCard(digits.replace(/(.{4})/g, '$1 ').trim())
  }

  function formatExpiry(value: string) {
    const digits = value.replace(/\D/g, '').slice(0, 4)
    setExpiry(digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      const result = await bookingApi.pay(booking.id, {
        card_number: card.replace(/\s/g, ''),
        card_holder: holder,
        expiry,
        cvc,
      })
      setPaid(true)
      window.setTimeout(() => onSuccess(result), 850)
    } catch (err: unknown) {
      const response = err as { response?: { status?: number; data?: { detail?: string } } }
      setError(response.response?.data?.detail ?? 'Платёж не прошёл. Проверьте данные карты.')
      if (response.response?.status === 410) setSeconds(0)
    } finally { setBusy(false) }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center overflow-y-auto bg-[#151326]/65 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget && !busy) onClose() }}>
      <div className="my-auto w-full max-w-[490px] overflow-hidden rounded-[26px] bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-black/[0.06] px-6 py-5">
          <div><div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-brand"><LockKeyhole size={13} /> Безопасная оплата</div><h2 className="mt-1 text-xl font-extrabold text-ink">Оплата билетов</h2></div>
          <button onClick={onClose} disabled={busy} className="icon-button" aria-label="Закрыть"><X /></button>
        </div>
        {paid ? (
          <div className="px-7 py-12 text-center"><CheckCircle2 size={54} className="mx-auto text-emerald-500" /><h3 className="mt-4 text-xl font-extrabold text-ink">Оплата прошла успешно!</h3><p className="mt-2 text-sm text-muted">Ваш электронный билет готовится.</p></div>
        ) : (
          <div className="p-6">
            <div className={`mb-5 flex items-center justify-between rounded-xl px-4 py-3 ${seconds < 60 ? 'bg-red-50 text-red-700' : 'bg-brand/5 text-brand'}`}>
              <span className="flex items-center gap-2 text-xs font-semibold"><Clock3 size={15} /> Бронь действует ещё</span><b className="text-lg tabular-nums">{formatTime(seconds)}</b>
            </div>
            {seconds <= 0 && <div className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">Время брони истекло. Закройте окно и выберите места заново.</div>}
            <div className="mb-5 rounded-xl bg-surface p-4">
              <div className="text-xs text-muted">{booking.event_title}</div>
              <div className="mt-2 flex items-center justify-between"><span className="text-sm font-semibold text-ink">{booking.seats.length} {booking.seats.length === 1 ? 'билет' : 'билета'}</span><b className="text-xl font-extrabold text-ink">{money(booking.total_amount)}</b></div>
              <div className="mt-2 text-[11px] text-muted">{booking.seats.map((seat) => `ряд ${seat.row}, место ${seat.number}`).join(' · ')}</div>
            </div>
            <form onSubmit={submit} className="space-y-4">
              <label className="form-label">Номер карты
                <div className="relative"><CreditCard size={17} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" /><input required minLength={12} maxLength={23} value={card} onChange={(e) => formatCard(e.target.value)} className="form-input !mt-2 !pl-11 tracking-wider" placeholder="0000 0000 0000 0000" inputMode="numeric" /></div>
              </label>
              <label className="form-label">Имя держателя<input required minLength={2} maxLength={60} value={holder} onChange={(e) => setHolder(e.target.value.toUpperCase())} className="form-input" placeholder="IVAN IVANOV" /></label>
              <div className="grid grid-cols-2 gap-3">
                <label className="form-label">Срок действия<input required value={expiry} onChange={(e) => formatExpiry(e.target.value)} className="form-input" placeholder="MM/YY" maxLength={5} inputMode="numeric" /></label>
                <label className="form-label">CVC<input required value={cvc} onChange={(e) => setCvc(e.target.value.replace(/\D/g, '').slice(0, 4))} className="form-input" placeholder="123" maxLength={4} inputMode="numeric" /></label>
              </div>
              {error && <div className="flex gap-2 rounded-xl bg-red-50 p-3 text-xs leading-5 text-red-700"><AlertCircle size={16} className="shrink-0" />{error}</div>}
              <button type="submit" disabled={busy || seconds <= 0} className="btn-primary w-full justify-center !py-3.5 disabled:opacity-40">{busy ? 'Обрабатываем платёж…' : `Оплатить ${money(booking.total_amount)}`}</button>
            </form>
            {onCancel && <button type="button" disabled={busy || cancelling} onClick={async () => { setCancelling(true); try { await bookingApi.cancel(booking.id); onCancel() } catch { setError('Не удалось отменить бронь. Обновите страницу.') } finally { setCancelling(false) } }} className="mt-3 w-full rounded-xl border border-red-200 py-3 text-xs font-bold text-red-600 hover:bg-red-50 disabled:opacity-50">{cancelling ? 'Отменяем бронь…' : 'Отменить бронь и освободить места'}</button>}
            <p className="mt-4 text-center text-[10px] leading-5 text-muted">Демонстрационный платёжный шлюз. Данные карты обрабатываются тестовым backend и не сохраняются в браузере.</p>
          </div>
        )}
      </div>
    </div>
  )
}
