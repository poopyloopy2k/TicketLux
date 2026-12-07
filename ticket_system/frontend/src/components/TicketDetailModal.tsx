import { useEffect, useState } from 'react'
import { CalendarDays, CheckCircle2, Clock3, MapPin, Printer, X } from 'lucide-react'
import { QRCodeSVG } from 'qrcode.react'
import { eventApi } from '../api'
import type { Booking, EventItem } from '../types'

const money = (value: number) => `${value.toLocaleString('ru-RU')} ₽`
const dateTime = (value: string) => new Intl.DateTimeFormat('ru-RU', {
  weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit',
}).format(new Date(value))
const dateOnly = (value: string) => new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit',
}).format(new Date(value))

export function TicketDetailModal({ booking, onClose }: { booking: Booking; onClose: () => void }) {
  const [event, setEvent] = useState<EventItem | null>(null)
  const [eventError, setEventError] = useState('')

  useEffect(() => {
    let active = true
    eventApi.get(booking.event_id).then((data) => { if (active) setEvent(data) })
      .catch(() => { if (active) setEventError('Дополнительные сведения о мероприятии временно недоступны.') })
    return () => { active = false }
  }, [booking.event_id])

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const ticketNumber = `TICKET-#${String(booking.id).padStart(8, '0')}`
  const qrValue = `TICKETLUX|${ticketNumber}|CODE:${booking.ticket_code ?? ''}|BOOKING:${booking.id}|EVENT:${booking.event_id}|SEATS:${booking.seats.map((s) => `${s.row}-${s.number}`).join(',')}`

  return (
    <div className="ticket-modal fixed inset-0 z-[100] flex items-center justify-center overflow-y-auto bg-[#17142A]/75 p-3 backdrop-blur-sm sm:p-6" role="dialog" aria-modal="true" aria-labelledby="ticket-detail-title" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div className="ticket-print-area relative my-auto w-full max-w-[760px] overflow-hidden rounded-[28px] bg-[#F7F5FC] shadow-2xl">
        <button onClick={onClose} className="no-print absolute right-4 top-4 z-10 grid h-10 w-10 place-items-center rounded-full bg-white/90 text-ink shadow hover:bg-white" aria-label="Закрыть билет"><X size={19}/></button>
        <div className="bg-gradient-to-br from-[#211A43] via-[#38296D] to-[#6549B9] px-6 pb-8 pt-8 text-white sm:px-10">
          <div className="flex items-center justify-between gap-3 pr-10">
            <div className="text-[10px] font-black tracking-[.28em] text-white/65">TICKETLUX · E-TICKET</div>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300/30 bg-emerald-300/15 px-3 py-1.5 text-[10px] font-bold text-emerald-100"><CheckCircle2 size={13}/> ОПЛАЧЕН</span>
          </div>
          <div className="mt-7 max-w-[570px]">
            <p className="text-xs font-semibold uppercase tracking-widest text-violet-200">{event?.category_label ?? 'Электронный билет'}</p>
            <h2 id="ticket-detail-title" className="mt-2 text-2xl font-black leading-tight sm:text-4xl">{booking.event_title}</h2>
            <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-white/75">
              <span className="inline-flex items-center gap-2"><CalendarDays size={15}/>{dateTime(booking.event_starts_at)}</span>
              <span className="inline-flex items-center gap-2"><MapPin size={15}/>{booking.event_city}</span>
            </div>
          </div>
        </div>

        <div className="ticket-perforation relative grid md:grid-cols-[1fr_230px]">
          <div className="p-6 sm:p-9">
            <div className="grid grid-cols-2 gap-x-5 gap-y-6">
              <div className="col-span-2"><div className="ticket-label">Площадка</div><div className="ticket-value">{booking.event_venue}</div><div className="mt-1 text-xs text-[#77728B]">{event?.venue_address || 'Точный адрес площадки не указан в карточке мероприятия'} · {booking.event_city}</div></div>
              <div><div className="ticket-label">Дата и время</div><div className="ticket-value">{dateTime(booking.event_starts_at)}</div></div>
              <div><div className="ticket-label">Дата покупки</div><div className="ticket-value">{booking.paid_at ? dateOnly(booking.paid_at) : 'Не указана'}</div></div>
              <div className="col-span-2"><div className="ticket-label">Ваши места</div><div className="mt-2 flex flex-wrap gap-2">{booking.seats.map((seat) => <span key={seat.seat_id} className="rounded-xl border border-[#E5E0F1] bg-white px-3 py-2 text-xs font-bold text-[#30274F]">Ряд {seat.row} · Место {seat.number}</span>)}</div></div>
              <div><div className="ticket-label">Стоимость заказа</div><div className="ticket-value text-xl">{money(booking.total_amount)}</div></div>
              <div><div className="ticket-label">Номер билета</div><div className="ticket-value font-mono text-xs">{ticketNumber}</div></div>
            </div>
            <div className="mt-7 rounded-2xl border border-violet-100 bg-white/80 p-4">
              <div className="flex items-center gap-2 text-xs font-extrabold text-[#34265E]"><Clock3 size={15}/> Памятка зрителю</div>
              <p className="mt-2 text-xs leading-6 text-[#716B82]">Покажите QR-код контролёру на входе. Вход обычно открывается за 40 минут до начала мероприятия. Рекомендуем прибыть заранее и иметь при себе документ, удостоверяющий личность.</p>
            </div>
            {eventError && <p className="mt-3 text-[11px] text-amber-700">{eventError}</p>}
          </div>
          <div className="flex flex-col items-center justify-center border-t border-dashed border-[#D8D0E9] bg-white/70 p-6 md:border-l md:border-t-0 md:p-7">
            <div className="rounded-2xl border border-[#ECE7F5] bg-white p-3 shadow-sm"><QRCodeSVG value={qrValue} size={176} level="H" includeMargin /></div>
            <div className="mt-4 text-center text-[10px] font-black tracking-[.22em] text-[#4B3B7A]">СКАНИРУЙТЕ НА ВХОДЕ</div>
            <div className="mt-2 break-all text-center font-mono text-[10px] text-[#8A849B]">{booking.ticket_code}</div>
            <div className="mt-6 w-full border-t border-dashed border-[#E4DEEF] pt-4 text-center"><div className="ticket-label">Идентификатор заказа</div><div className="mt-1 font-mono text-sm font-bold text-[#30274F]">#{booking.id}</div></div>
          </div>
        </div>
        <div className="no-print flex flex-col-reverse gap-3 border-t border-[#E8E3F0] bg-white px-6 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-9">
          <p className="text-[10px] leading-5 text-[#8A849B]">Электронный билет действителен при предъявлении QR-кода.</p>
          <button onClick={() => window.print()} className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#5C43A5] px-5 py-3 text-xs font-extrabold text-white shadow-lg shadow-violet-900/15 hover:bg-[#493486]"><Printer size={15}/> Печать / Сохранить</button>
        </div>
      </div>
      <style>{`
        .ticket-label{font-size:9px;font-weight:800;letter-spacing:.15em;text-transform:uppercase;color:#918AA5;margin-bottom:6px}
        .ticket-value{font-size:13px;font-weight:800;color:#30274F;line-height:1.45}
        @media(min-width:768px){.ticket-perforation:before,.ticket-perforation:after{content:"";position:absolute;left:calc(100% - 230px - 1px);width:18px;height:18px;border-radius:50%;background:#17142A;transform:translateX(-50%);z-index:2}.ticket-perforation:before{top:-9px}.ticket-perforation:after{bottom:-9px}}
        @media print{ @page{size:auto;margin:12mm} body *{visibility:hidden!important}.ticket-print-area,.ticket-print-area *{visibility:visible!important}.ticket-modal{position:absolute!important;inset:0!important;display:block!important;overflow:visible!important;padding:0!important;background:white!important;backdrop-filter:none!important}.ticket-print-area{position:static!important;width:100%!important;max-width:none!important;margin:0!important;box-shadow:none!important;border:1px solid #ddd!important;break-inside:avoid}.no-print{display:none!important}.ticket-perforation:before,.ticket-perforation:after{background:white!important} }
      `}</style>
    </div>
  )
}
