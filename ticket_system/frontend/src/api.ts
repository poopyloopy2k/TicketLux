import axios from 'axios'
import type {
  AuthResponse, Booking, EventItem, FiltersMeta, Notification,
  Recommendation, SeatMap, SeatStatus, User,
} from './types'

export const api = axios.create({ baseURL: '/api', timeout: 15000 })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('ticketlux_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export const authApi = {
  login: async (email: string, password: string) =>
    (await api.post<AuthResponse>('/auth/login', { email, password })).data,
  register: async (full_name: string, email: string, password: string) =>
    (await api.post<AuthResponse>('/auth/register', { full_name, email, password })).data,
  me: async () => (await api.get<User>('/auth/me')).data,
}

export interface EventQuery {
  q?: string
  category?: string
  city?: string
  min_price?: number
  max_price?: number
  sort?: 'date' | 'price_asc' | 'price_desc' | 'popularity'
  limit?: number
}

export const eventApi = {
  list: async (params: EventQuery = {}) =>
    (await api.get<EventItem[]>('/events/', { params })).data,
  filters: async () => (await api.get<FiltersMeta>('/events/meta/filters')).data,
  get: async (id: number) => (await api.get<EventItem>(`/events/${id}`)).data,
  view: async (id: number) => api.post(`/events/${id}/view`),
  seats: async (id: number) => (await api.get<SeatMap>(`/events/${id}/seats`)).data,
}

export const recommendationApi = {
  list: async (limit = 8) =>
    (await api.get<Recommendation[]>('/recommendations/', { params: { limit } })).data,
  track: async (event_id: number, kind: 'view' | 'like' = 'view') =>
    api.post('/recommendations/interactions', { event_id, kind }),
}

export const bookingApi = {
  seatStatus: async (eventId: number) =>
    (await api.get<SeatStatus>(`/bookings/events/${eventId}/seat-status`)).data,
  create: async (event_id: number, seat_ids: number[]) =>
    (await api.post<Booking>('/bookings/', { event_id, seat_ids })).data,
  get: async (bookingId: number) =>
    (await api.get<Booking>(`/bookings/${bookingId}`)).data,
  pay: async (bookingId: number, payload: {
    card_number: string; card_holder: string; expiry: string; cvc: string
  }) => (await api.post<Booking>(`/bookings/${bookingId}/pay`, payload)).data,
  mine: async () => (await api.get<Booking[]>('/bookings/my')).data,
  cancel: async (bookingId: number) =>
    (await api.delete<Booking>(`/bookings/${bookingId}`)).data,
}

export const notificationApi = {
  list: async () => (await api.get<Notification[]>('/notifications/')).data,
  unread: async () => (await api.get<{ unread: number }>('/notifications/unread-count')).data,
  readAll: async () => (await api.post<{ unread: number }>('/notifications/read-all')).data,
  read: async (id: number) => (await api.post<Notification>(`/notifications/${id}/read`)).data,
}
