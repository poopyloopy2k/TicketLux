# TicketLux — микросервисное приложение для поиска и бронирования билетов

Курсовая работа: «Разработка микросервисного веб-приложения для поиска и бронирования
билетов на мероприятия с интеллектуальным подбором предложений».

## Архитектура

| Компонент               | Назначение                                              |
|-------------------------|---------------------------------------------------------|
| gateway (Nginx, :80)    | Единая точка входа: `/` → frontend, `/api/*` → сервисы  |
| auth-service            | Регистрация, вход, JWT                                  |
| event-service           | Каталог мероприятий, схема мест, обложки, seed-данные   |
| booking-service         | Блокировка мест в Redis (10 мин), оплата, события в RabbitMQ |
| notification-service    | Воркер RabbitMQ + API уведомлений                       |
| recommendation-service  | ML-рекомендации (scikit-learn)                          |
| frontend                | React + TypeScript + Vite + Tailwind                    |
| postgres / redis / rabbitmq | Инфраструктура                                      |

## Запуск

```bash
docker compose up --build
```

Приложение: http://localhost  
RabbitMQ UI: http://localhost:15672 (guest / guest)  
Swagger: http://localhost/api/auth/docs, http://localhost/api/events/docs

Демо-аккаунт: `demo@ticketlux.ru` / `demo12345`

Полный сброс данных: `docker compose down -v`


