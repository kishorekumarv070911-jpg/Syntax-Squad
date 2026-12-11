
TOPICS = (
    'Mechanics',
    'Thermodynamics',
    'Electricity',
    'Waves',
    'Optics',
    'Physical Chemistry',
    'Inorganic Chemistry',
    'Organic Chemistry',
    'Botany',
    'Zoology',
)

QUESTIONS_PER_TOPIC = 300
SETTER_COUNT = 40
QUESTIONS_PER_SETTER = 75

DIFFICULTIES = tuple(
    -2.5 + 0.625 * i for i in range(9)
)

TOTAL_QUESTIONS = len(TOPICS) * QUESTIONS_PER_TOPIC
