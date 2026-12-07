import { useState, type FormEvent } from 'react'
import { ArrowLeft, Ticket } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

export function LoginPage() {
  const { signIn, signUp } = useAuth()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  async function submit(e: FormEvent) {
    e.preventDefault(); setError(''); setBusy(true)
    try {
      if (mode === 'login') await signIn(email, password)
      else await signUp(name, email, password)
      navigate('/account')
    } catch (err: unknown) {
      const message = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(typeof message === 'string' ? message : 'Не удалось выполнить вход. Проверьте данные и попробуйте ещё раз.')
    } finally { setBusy(false) }
  }

  return (
    <main className="container-shell grid min-h-[calc(100vh-76px)] place-items-center py-12">
      <div className="w-full max-w-[460px] rounded-[28px] border border-black/[0.05] bg-white p-8 shadow-card sm:p-10">
        <Link to="/" className="mb-8 inline-flex items-center gap-2 text-sm font-semibold text-muted hover:text-brand"><ArrowLeft size={16} /> На главную</Link>
        <div className="mb-6 grid h-12 w-12 place-items-center rounded-2xl bg-brand text-white"><Ticket /></div>
        <h1 className="text-3xl font-extrabold tracking-tight text-ink">{mode === 'login' ? 'С возвращением!' : 'Создать аккаунт'}</h1>
        <p className="mt-2 text-sm text-muted">{mode === 'login' ? 'Войдите, чтобы продолжить выбирать впечатления.' : 'Зарегистрируйтесь, чтобы бронировать лучшие места.'}</p>
        <form onSubmit={submit} className="mt-8 space-y-4">
          {mode === 'register' && <label className="form-label">Ваше имя<input required minLength={2} value={name} onChange={(e) => setName(e.target.value)} className="form-input" placeholder="Александр" /></label>}
          <label className="form-label">Электронная почта<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="form-input" placeholder="name@example.com" /></label>
          <label className="form-label">Пароль<input required minLength={6} type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="form-input" placeholder="Не менее 6 символов" /></label>
          {error && <p className="rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          <button disabled={busy} className="btn-primary w-full justify-center !py-3.5">{busy ? 'Подождите…' : mode === 'login' ? 'Войти' : 'Зарегистрироваться'}</button>
        </form>
        <p className="mt-6 text-center text-sm text-muted">{mode === 'login' ? 'Впервые на TicketLux?' : 'Уже есть аккаунт?'}{' '}
          <button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }} className="font-bold text-brand">{mode === 'login' ? 'Создать аккаунт' : 'Войти'}</button>
        </p>
      </div>
    </main>
  )
}
