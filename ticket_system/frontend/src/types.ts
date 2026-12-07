export interface User {
  id: number
  email: string
  full_name: string
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface EventItem {
  id: number
  title: string
  category: string
  category_label: string
  description: string
  venue: string
  venue_address: string
  layout_type: 'concert' | 'theatre' | 'stadium' | 'cinema' | 'free_seating' | string
  city: string
  starts_at: string
  price_from: number
  image_url: string
  tags: string[]
  age_limit: number
  popularity: number
  hall_rows: number
  hall_cols: number
}

export interface Category {
  key: string
  label: string
  count: number
}

export interface FiltersMeta {
  categories: Category[]
  cities: string[]
  min_price: number
  max_price: number
}

export interface Recommendation {
  event: EventItem
  score: number
  reason: string
  algorithm: 'personalized' | 'popular' | 'similar'
}

export interface Seat {
  id: number
  row: number
  number: number
  zone: string
  price: number
}

export interface SeatZone {
  zone: string
  label: string
  price: number
  color: string
}

export interface SeatMap {
  event_id: number
  rows: number
  cols: number
  zones: SeatZone[]
  seats: Seat[]
}

export interface SeatStatus {
  event_id: number
  sold: number[]
  locked: number[]
  mine: number[]
}

export interface BookingSeat {
  seat_id: number
  row: number
  number: number
  zone: string
  price: number
}

export interface Booking {
  id: number
  status: 'pending' | 'paid' | 'cancelled' | 'expired'
  event_id: number
  event_title: string
  event_venue: string
  event_city: string
  event_starts_at: string
  total_amount: number
  created_at: string
  expires_at: string
  paid_at: string | null
  seconds_left: number
  ticket_code: string | null
  seats: BookingSeat[]
}

export interface Notification {
  id: number
  kind: string
  title: string
  message: string
  booking_id: number | null
  event_id: number | null
  is_read: boolean
  created_at: string
}
