import asyncio
import logging
import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.constants import ZONE_MULTIPLIERS, layout_for_category, zone_for_row
from app.database import SessionLocal, engine, init_db
from app.models import Event, Seat

logger = logging.getLogger("event-service.seed")

# day — через сколько дней событие, hour — час начала (UTC)
EVENTS: list[dict] = [{'title': 'Симфонический оркестр: Саундтреки Hans Zimmer',
  'category': 'concert',
  'venue': 'Большой зал «Аврора»',
  'city': 'Москва',
  'day': 6,
  'hour': 18,
  'price': 1800,
  'rows': 12,
  'cols': 16,
  'age': 6,
  'popularity': 64,
  'tags': 'orchestra,concert,symphony',
  'description': 'Вечер симфонической музыки с главными темами из «Интерстеллара», «Начала», «Гладиатора» и '
                 'других известных фильмов. Большой оркестр, выразительная акустика и видеоряд на экране над '
                 'сценой.',
  'image_url': 'https://images.digitalconcerthall.com/cms/thumbnails/1280x720/images/core/76c1cdd5b126c6806155c3dd5aeb0b0f.jpg'},
 {'title': 'Рок-фестиваль «Громче»: три сцены живого звука',
  'category': 'concert',
  'venue': 'Open Air Arena',
  'city': 'Москва',
  'day': 9,
  'hour': 16,
  'price': 2500,
  'rows': 14,
  'cols': 20,
  'age': 16,
  'popularity': 120,
  'tags': 'rock-concert,live-music,guitar',
  'description': 'Однодневный open-air с рок-группами, мощными гитарными сетами и большой главной сценой. В '
                 'программе — молодые команды, специальные гости и вечерний хедлайнер.',
  'image_url': 'https://cdn.vaol.hu/2023/08/PX-ruOkI00hmdiZuYbIFlGty88oTDSDFVceUurLC__0/fill/1347/758/no/1/aHR0cHM6Ly9jbXNjZG4uYXBwLmNvbnRlbnQucHJpdmF0ZS9jb250ZW50LzNjOTQwZjY5OTkxZjQ0NmM5YzkwZGJkYTMzY2RjM2M1.jpg'},
 {'title': 'Electronic Pulse: ночь электронной музыки',
  'category': 'concert',
  'venue': 'Клуб «Нулевой меридиан»',
  'city': 'Санкт-Петербург',
  'day': 13,
  'hour': 20,
  'price': 2200,
  'rows': 10,
  'cols': 14,
  'age': 18,
  'popularity': 88,
  'tags': 'dj,electronic-music,concert-stage',
  'description': 'Ночной лайв с электронными артистами, световыми инсталляциями и танцполом перед сценой. '
                 'Несколько сетов сменяют друг друга до позднего вечера.',
  'image_url': 'https://whatsupbeds.com/rails/active_storage/blobs/proxy/eyJfcmFpbHMiOnsiZGF0YSI6MjQ2NjUsInB1ciI6ImJsb2JfaWQifX0%3D--86f2dbb8a3d303e68ae3c19abee2d890511eca89/HiddenFestivalMK2025.jpg'},
 {'title': 'Jazz Night: квартет саксофона и фортепиано',
  'category': 'concert',
  'venue': 'Театр-салон «Старая сцена»',
  'city': 'Санкт-Петербург',
  'day': 16,
  'hour': 19,
  'price': 1900,
  'rows': 8,
  'cols': 12,
  'age': 12,
  'popularity': 47,
  'tags': 'jazz-band,saxophone,live-music',
  'description': 'Камерный джазовый концерт: саксофон, контрабас, фортепиано и ударные. В программе — '
                 'классика свинга и авторские импровизации.',
  'image_url': 'https://bmc.hu/storage/images/2019/12/large_1207_eastern-boundary-1.jpg'},
 {'title': '«Ромео и Джульетта»: классическая постановка',
  'category': 'theatre',
  'venue': 'Драматический театр им. Островского',
  'city': 'Санкт-Петербург',
  'day': 8,
  'hour': 19,
  'price': 1500,
  'rows': 12,
  'cols': 16,
  'age': 12,
  'popularity': 71,
  'tags': 'theatre-stage,actors,shakespeare',
  'description': 'Трагедия Шекспира в классической сценической постановке с выразительной актёрской игрой, '
                 'историческими костюмами и живым музыкальным сопровождением.',
  'image_url': 'https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Балет «Лебединое озеро»',
  'category': 'theatre',
  'venue': 'Театр оперы и балета «Северная столица»',
  'city': 'Санкт-Петербург',
  'day': 21,
  'hour': 18,
  'price': 2800,
  'rows': 12,
  'cols': 18,
  'age': 0,
  'popularity': 95,
  'tags': 'ballet,dancers,theatre-stage',
  'description': 'Знаменитый балет Чайковского в исполнении труппы театра. Большая сцена, классическая '
                 'хореография, оркестр и декорации в традициях русского балета.',
  'image_url': 'https://www.blackpoolgrand.co.uk/app/uploads/2018/01/Russian-Ballet-Swan-Lake-1024x716.jpg'},
 {'title': '«Мастер и Маргарита»: музыкальный спектакль',
  'category': 'theatre',
  'venue': 'Театр мюзикла «Арбат»',
  'city': 'Москва',
  'day': 26,
  'hour': 19,
  'price': 2400,
  'rows': 12,
  'cols': 16,
  'age': 16,
  'popularity': 83,
  'tags': 'musical,theatre-stage,actors',
  'description': 'Масштабный музыкальный спектакль по роману Михаила Булгакова: драматическая сценография, '
                 'ансамбль артистов, вокальные номера и световые эффекты.',
  'image_url': 'https://images.unsplash.com/photo-1503095396549-807759245b35?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Большой Stand-Up вечер: лучшие комики',
  'category': 'standup',
  'venue': 'Comedy Club «Угол»',
  'city': 'Москва',
  'day': 4,
  'hour': 20,
  'price': 1200,
  'rows': 8,
  'cols': 12,
  'age': 18,
  'popularity': 58,
  'tags': 'standup-comedy,comedian,microphone',
  'description': 'На одной сцене — несколько комиков с новыми монологами, наблюдениями о повседневной жизни '
                 'и импровизацией с залом. Вечер живого юмора без телевизионного монтажа.',
  'image_url': 'https://www.dansodertour.com/assets/images/dan_soder2_1765388209.jpg'},
 {'title': 'Stand-Up тур «Без фильтров»: сольные выступления',
  'category': 'standup',
  'venue': 'Концертный зал «Невский»',
  'city': 'Санкт-Петербург',
  'day': 12,
  'hour': 19,
  'price': 1400,
  'rows': 10,
  'cols': 14,
  'age': 18,
  'popularity': 76,
  'tags': 'standup-comedy,comedy-club,comedian',
  'description': 'Туровая программа с авторскими монологами, сатирой и историями из жизни. Камерная '
                 'площадка, микрофон, прожектор и непосредственный контакт со зрителями.',
  'image_url': 'https://m.media-amazon.com/images/M/MV5BYjkyZWI4NDQtY2JlMy00M2Q1LWIwMDQtNmQ5NWVjZjYzODUzXkEyXkFqcGc%40._V1_FMjpg_UX1000_.jpg'},
 {'title': 'Футбольное дерби: Спартак — Зенит',
  'category': 'sport',
  'venue': 'Стадион «Метеор Арена»',
  'city': 'Москва',
  'day': 7,
  'hour': 17,
  'price': 900,
  'rows': 14,
  'cols': 20,
  'age': 6,
  'popularity': 134,
  'tags': 'football,football-stadium,soccer-match',
  'description': 'Большой матч двух принципиальных соперников. Поле, трибуны, фанатские сектора и атмосфера '
                 'настоящего футбольного вечера.',
  'image_url': 'https://sc02.alicdn.com/kf/H0e2bf5da223e44b4bbe0a9a96c9dffc9T.png'},
 {'title': 'Хоккейное дерби: Динамо — СКА',
  'category': 'sport',
  'venue': 'Ледовая арена «Нева»',
  'city': 'Санкт-Петербург',
  'day': 11,
  'hour': 18,
  'price': 1100,
  'rows': 14,
  'cols': 20,
  'age': 6,
  'popularity': 109,
  'tags': 'ice-hockey,hockey-arena,ice-rink',
  'description': 'Матч на льду между двумя сильными клубами. Быстрые смены, силовая борьба, броски по '
                 'воротам и шум трибун ледовой арены.',
  'image_url': 'https://icefighters.de/fileadmin/redaktion/img/news/2025/IMG_1015.jpeg'},
 {'title': 'Баскетбол: финал чемпионата — решающий матч',
  'category': 'sport',
  'venue': 'Дворец спорта «Олимпийский»',
  'city': 'Москва',
  'day': 18,
  'hour': 17,
  'price': 800,
  'rows': 12,
  'cols': 18,
  'age': 0,
  'popularity': 69,
  'tags': 'basketball,basketball-arena,basketball-game',
  'description': 'Финальная игра сезона с участием сильнейших команд лиги. Баскетбольная площадка, трибуны, '
                 'группы поддержки и церемония награждения.',
  'image_url': 'https://www.atlanticohoy.com/uploads/s1/31/84/56/0/disen-o-sin-ti-tulo-4.webp'},
 {'title': 'Выставка современного цифрового искусства',
  'category': 'exhibition',
  'venue': 'Галерея «Форма»',
  'city': 'Казань',
  'day': 5,
  'hour': 18,
  'price': 900,
  'rows': 8,
  'cols': 12,
  'age': 12,
  'popularity': 61,
  'tags': 'digital-art,art-gallery,modern-art',
  'description': 'Экспозиция цифровых художников: интерактивные проекции, мультимедийные инсталляции и '
                 'световые объекты. Посетители могут исследовать работы в собственном темпе.',
  'image_url': 'https://images.unsplash.com/photo-1577083552431-6e5fd01aa342?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Импрессионисты: от Моне до Ренуара',
  'category': 'exhibition',
  'venue': 'Музей изящных искусств',
  'city': 'Екатеринбург',
  'day': 10,
  'hour': 11,
  'price': 1200,
  'rows': 9,
  'cols': 12,
  'age': 6,
  'popularity': 74,
  'tags': 'impressionist-painting,art-museum,paintings',
  'description': 'Выставка живописи о развитии импрессионизма: пейзажи, городские сцены и портреты. К '
                 'экспозиции подготовлены аудиогид и кураторские экскурсии.',
  'image_url': 'https://www.sortiraparis.com/images/80/87034/464260-berthe-morisot-au-musee-d-orsay-8.jpg'},
 {'title': 'Архитектура будущего: макеты новых городов',
  'category': 'exhibition',
  'venue': 'Центр дизайна «Квартал»',
  'city': 'Новосибирск',
  'day': 15,
  'hour': 12,
  'price': 750,
  'rows': 7,
  'cols': 14,
  'age': 0,
  'popularity': 42,
  'tags': 'architecture-models,architecture-exhibition,city-design',
  'description': 'Выставка архитектурных макетов и концепций городской среды. На стендах представлены '
                 'проекты общественных пространств, жилых кварталов и транспортных узлов.',
  'image_url': 'https://images.unsplash.com/photo-1561214115-f2f134cc4912?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Фестиваль короткометражного кино «Кадр»',
  'category': 'cinema',
  'venue': 'Киноцентр «Премьер»',
  'city': 'Нижний Новгород',
  'day': 7,
  'hour': 17,
  'price': 650,
  'rows': 8,
  'cols': 14,
  'age': 16,
  'popularity': 82,
  'tags': 'movie-theater,cinema-screen,film-festival',
  'description': 'Подборка независимых короткометражных фильмов разных жанров. После отдельных сеансов '
                 'проходят обсуждения с режиссёрами и авторами картин.',
  'image_url': 'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Городской open-air: музыка, фуд-корт и летняя сцена',
  'category': 'cinema',
  'venue': 'Парк «Южный»',
  'city': 'Сочи',
  'day': 12,
  'hour': 13,
  'price': 1100,
  'rows': 10,
  'cols': 16,
  'age': 0,
  'popularity': 101,
  'tags': 'music-festival,food-festival,outdoor-concert',
  'description': 'Городской фестиваль под открытым небом с локальными музыкальными группами, '
                 'гастрономическими корнерами и вечерней концертной программой.',
  'image_url': 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Кино под звёздами: вечерний показ на большом экране',
  'category': 'cinema',
  'venue': 'Летний кинотеатр «Маяк»',
  'city': 'Калининград',
  'day': 17,
  'hour': 20,
  'price': 500,
  'rows': 8,
  'cols': 14,
  'age': 12,
  'popularity': 57,
  'tags': 'outdoor-cinema,movie-screen,open-air-film',
  'description': 'Вечерний кинопоказ под открытым небом. Большой экран, удобная рассадка и атмосферная '
                 'площадка для просмотра фильма вместе с друзьями.',
  'image_url': 'https://images.unsplash.com/photo-1440404653325-ab127d49abc1?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Фотография: от идеи до кадра',
  'category': 'workshop',
  'venue': 'Творческая студия «Фокус»',
  'city': 'Казань',
  'day': 6,
  'hour': 12,
  'price': 1600,
  'rows': 6,
  'cols': 10,
  'age': 12,
  'popularity': 49,
  'tags': 'фотография,мастер-класс,камера,творчество',
  'description': 'Практический мастер-класс по композиции, свету и работе с камерой. Участники создадут '
                 'собственную серию снимков.',
  'image_url': 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Керамика своими руками',
  'category': 'workshop',
  'venue': 'Мастерская «Глина»',
  'city': 'Екатеринбург',
  'day': 9,
  'hour': 14,
  'price': 1900,
  'rows': 6,
  'cols': 10,
  'age': 8,
  'popularity': 53,
  'tags': 'керамика,ремесло,творчество,гончарный круг',
  'description': 'Знакомство с гончарным делом: лепка, формовка и декорирование изделия под руководством '
                 'мастера.',
  'image_url': 'https://images.unsplash.com/photo-1565193566173-7a0ee3dbe261?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Основы программирования на Python',
  'category': 'workshop',
  'venue': 'Технопарк «Сфера»',
  'city': 'Новосибирск',
  'day': 14,
  'hour': 11,
  'price': 1300,
  'rows': 6,
  'cols': 12,
  'age': 12,
  'popularity': 68,
  'tags': 'python,программирование,технологии,обучение',
  'description': 'Практическое занятие для начинающих: переменные, условия и небольшая программа под '
                 'руководством наставника.',
  'image_url': 'https://images.unsplash.com/photo-1522202176988-66273c2fd55f?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Акустика на крыше: живой вокал и гитара',
  'category': 'concert',
  'venue': 'Крыша «Высота»',
  'city': 'Нижний Новгород',
  'day': 19,
  'hour': 19,
  'price': 2100,
  'rows': 8,
  'cols': 14,
  'age': 16,
  'popularity': 91,
  'tags': 'acoustic-concert,guitarist,singer-live',
  'description': 'Камерный концерт с живым вокалом и акустическими инструментами на открытой площадке. В '
                 'программе — авторские песни и известные мелодии в новых аранжировках.',
  'image_url': 'https://images.unsplash.com/photo-1506157786151-b8491531f063?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Импров-комедия «Без сценария»: шоу из ваших идей',
  'category': 'standup',
  'venue': 'Сцена «Комната»',
  'city': 'Сочи',
  'day': 22,
  'hour': 20,
  'price': 1000,
  'rows': 8,
  'cols': 12,
  'age': 16,
  'popularity': 63,
  'tags': 'improv-comedy,comedy-stage,microphone',
  'description': 'Комедийное импровизационное шоу, в котором сцены и шутки рождаются из предложений '
                 'зрителей. Каждый вечер получается уникальным.',
  'image_url': 'https://images.unsplash.com/photo-1527224857830-43a7acc85260?auto=format&fit=crop&w=800&q=80'},
 {'title': 'Гала-балет: звёзды классической сцены',
  'category': 'theatre',
  'venue': 'Театр балета «Гармония»',
  'city': 'Калининград',
  'day': 25,
  'hour': 18,
  'price': 2600,
  'rows': 12,
  'cols': 16,
  'age': 6,
  'popularity': 87,
  'tags': 'ballet-performance,ballet-dancers,opera-house',
  'description': 'Гала-вечер с избранными фрагментами мировой балетной классики в исполнении солистов и '
                 'кордебалета. Театральная сцена, оркестр и классические костюмы.',
  'image_url': 'https://1gr.cz/fotky/lidovky/24/062/cl8/HMAa3fc3e5fcb_51martindivisek_div_6554.jpg'},
 {'title': 'Городской полумарафон «Пульс города»',
  'category': 'sport',
  'venue': 'Центральная набережная',
  'city': 'Казань',
  'day': 28,
  'hour': 9,
  'price': 400,
  'rows': 10,
  'cols': 12,
  'age': 0,
  'popularity': 72,
  'tags': 'road-running,marathon-runners,city-race',
  'description': 'Массовый городской забег с дистанциями для начинающих и опытных спортсменов. Стартовый '
                 'городок, трасса по набережной, пункты поддержки и медали финишёрам.',
  'image_url': 'https://img.championat.com/3t0-O4FGJORNRGe5_blixQxHfn7luCiD14QDhM28s0I/p%28w%3A1350/h%3A900%29/news/big/v/k/moskovskij-marafon_1776174651889612681.jpg'}]


EVENT_IMAGE_OVERRIDES: dict[str, str] = {}

OLD_TITLE_ALIASES: dict[str, str] = {'Симфонический оркестр: Саундтреки Hans Zimmer': 'Симфонический оркестр: Чайковский. Времена года', 'Рок-фестиваль «Громче»: три сцены живого звука': 'Рок-фестиваль «Гроза»', 'Electronic Pulse: ночь электронной музыки': 'Aurora Beats: электронный лайв-сет', 'Jazz Night: квартет саксофона и фортепиано': 'Джазовый вечер при свечах', '«Ромео и Джульетта»: классическая постановка': 'Ромео и Джульетта', 'Балет «Лебединое озеро»': 'Щелкунчик. Балет в двух действиях', '«Мастер и Маргарита»: музыкальный спектакль': 'Мастер и Маргарита. Мюзикл', 'Большой Stand-Up вечер: лучшие комики': 'Стендап-вечер «Острые углы»', 'Stand-Up тур «Без фильтров»: сольные выступления': 'Большой стендап-тур «Без цензуры»', 'Футбольное дерби: Спартак — Зенит': 'Футбол: Столичное дерби', 'Хоккейное дерби: Динамо — СКА': 'Хоккей: Кубок Северной столицы, полуфинал', 'Баскетбол: финал чемпионата — решающий матч': 'Баскетбол: финал Лиги Содружества', 'Выставка современного цифрового искусства': 'Ночь современного искусства', 'Импрессионисты: от Моне до Ренуара': 'Импрессионисты: свет и цвет', 'Архитектура будущего: макеты новых городов': 'Архитектура будущего: выставка макетов', 'Фестиваль короткометражного кино «Кадр»': 'Фестиваль короткого метра «Кадр»', 'Городской open-air: музыка, фуд-корт и летняя сцена': 'Фестиваль уличной еды и музыки', 'Кино под звёздами: вечерний показ на большом экране': 'Кинопоказ под открытым небом', 'Акустика на крыше: живой вокал и гитара': 'Акустический концерт на крыше', 'Импров-комедия «Без сценария»: шоу из ваших идей': 'Импровизационное шоу «Без сценария»', 'Гала-балет: звёзды классической сцены': 'Гала-балет: вечная классика', 'Городской полумарафон «Пульс города»': 'Городской забег «Пульс города»'}


def _round_price(value: float) -> int:
    return int(math.ceil(value / 10.0) * 10)


async def seed_database() -> int:
    """Идемпотентно обновляет каталог из 25 событий и создаёт места только для новых событий."""
    async with SessionLocal() as session:
        existing_rows = (await session.execute(select(Event))).scalars().all()
        existing_by_title = {event.title: event for event in existing_rows}
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        created = 0
        for item in EVENTS:
            event = existing_by_title.get(item["title"]) or existing_by_title.get(OLD_TITLE_ALIASES.get(item["title"], ""))
            if event is None:
                event = Event(
                    title=item["title"], category=item["category"], description=item["description"],
                    venue=item["venue"], venue_address=item.get("venue_address", ""),
                    layout_type=item.get("layout_type") or layout_for_category(item["category"]), city=item["city"],
                    starts_at=today + timedelta(days=item["day"], hours=item["hour"]),
                    price_from=item["price"],
                    image_url=item.get("image_url") or EVENT_IMAGE_OVERRIDES.get(item["title"], ""),
                    tags=item["tags"], age_limit=item["age"], popularity=item["popularity"],
                    hall_rows=item["rows"], hall_cols=item["cols"],
                )
                session.add(event)
                await session.flush()
                seats = []
                for row in range(1, item["rows"] + 1):
                    zone = zone_for_row(row, item["rows"], item["category"])
                    price = _round_price(item["price"] * ZONE_MULTIPLIERS[zone])
                    for number in range(1, item["cols"] + 1):
                        seats.append(Seat(event_id=event.id, row=row, number=number, zone=zone, price=price))
                session.add_all(seats)
                created += 1
            else:
                event.title = item["title"]
                event.category = item["category"]
                event.description = item["description"]
                event.venue = item["venue"]
                event.venue_address = item.get("venue_address", event.venue_address or "")
                event.layout_type = item.get("layout_type") or layout_for_category(item["category"])
                event.city = item["city"]
                event.price_from = item["price"]
                event.image_url = item.get("image_url") or EVENT_IMAGE_OVERRIDES.get(item["title"], event.image_url)
                event.tags = item["tags"]
                event.age_limit = item["age"]
                event.popularity = max(event.popularity, item["popularity"])

            # Переназначаем зоны мест для текущей категории, не меняя seat.id:
            # существующие бронирования продолжают ссылаться на те же места.
            seat_rows = (await session.execute(
                select(Seat).where(Seat.event_id == event.id)
            )).scalars().all()
            for seat in seat_rows:
                seat.zone = zone_for_row(seat.row, item["rows"], item["category"])
                seat.price = _round_price(item["price"] * ZONE_MULTIPLIERS[seat.zone])
        await session.commit()
        logger.info("Seed завершён: добавлено %s, всего в seed %s", created, len(EVENTS))
        return created


async def shift_past_events() -> int:
    """Если демо запускают спустя время, переносит прошедшие события в будущее."""
    now = datetime.now(timezone.utc)
    shifted = 0
    async with SessionLocal() as session:
        events = (await session.execute(select(Event))).scalars().all()
        for event in events:
            starts_at = event.starts_at
            if starts_at.tzinfo is None:
                starts_at = starts_at.replace(tzinfo=timezone.utc)
            if starts_at < now:
                missed_days = (now - starts_at).days
                steps = missed_days // 30 + 1
                event.starts_at = starts_at + timedelta(days=30 * steps)
                shifted += 1
        if shifted:
            await session.commit()
            logger.info("Перенесено прошедших мероприятий: %s", shifted)
    return shifted


async def _main() -> None:
    logging.basicConfig(level=logging.INFO)
    await init_db()
    await seed_database()
    await shift_past_events()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(_main())
