"""Category-scoped listing descriptions generated locally, without network calls."""
import re


SUBJECTS = {
    'Транспорт': 'транспорт', 'Недвижимость': 'недвижимость',
    'Бизнесы': 'бизнес', 'Номера': 'игровой номер',
    'Аксессуары': 'аксессуар', 'Скины': 'скин персонажа',
    'Кейсы': 'кейсы', 'Прочее': 'игровой предмет',
}
FACTS = {
    'Бизнесы': {'location': 'Местоположение', 'income': 'Доход', 'expenses': 'Расходы',
                'reason': 'Причина продажи', 'advantages': 'Преимущества', 'included': 'Что входит в продажу'},
    'Транспорт': {'mileage': 'Пробег, км', 'owners': 'Владельцев по ПТС', 'tuning': 'Тюнинг', 'wear': 'Износ, %'},
    'Недвижимость': {'location': 'Местоположение', 'kiosk': 'Номер киоска', 'hours': 'Срок аренды, ч'},
    'Аксессуары': {'source': 'Источник', 'slots': 'Слотов'},
    'Кейсы': {'quantity': 'Количество'},
}
LIMITS = {'Транспорт': 220, 'Недвижимость': 300, 'Номера': 300}
VERBS = {'sell': 'Продам', 'buy': 'Куплю', 'rent': 'Сдаю'}


def prepare(data, categories, subcategories):
    if not isinstance(data, dict):
        raise ValueError('Некорректные данные объявления')
    def field(value, limit):
        if not isinstance(value, str):
            return ''
        return ' '.join(value.split())[:limit].strip()
    category = field(data.get('category'), 40)
    sub = field(data.get('subcategory'), 40)
    kind = data.get('kind')
    if category not in categories or not isinstance(kind, str) or kind not in VERBS:
        raise ValueError('Выберите категорию и тип объявления')
    allowed = subcategories.get(category, [])
    if allowed and sub and sub not in allowed:
        raise ValueError('Подкатегория не относится к выбранной категории')
    if kind == 'rent' and (category, sub) != ('Недвижимость', 'Огороды'):
        raise ValueError('Аренда доступна только для огородов')
    title = field(data.get('title'), 80)
    title = re.sub(r'^(куплю|продам|сдаю|ищу|продаю|сниму)\s+', '', title, flags=re.I).rstrip('.!? ')
    item = field(data.get('item'), 100) or title or SUBJECTS.get(category, category.lower())
    price = data.get('price')
    price = price if isinstance(price, int) and not isinstance(price, bool) and 1 <= price <= 1_000_000_000 else None
    raw_facts = data.get('facts')
    raw_facts = raw_facts if isinstance(raw_facts, dict) else {}
    facts = {}
    for key, label in FACTS.get(category, {}).items():
        if kind == 'buy' and category in ('Бизнесы', 'Транспорт') and key != 'location':
            continue
        value = field(raw_facts.get(key), 50)
        if value:
            facts[label] = value
    return {'category': category, 'subcategory': sub, 'kind': kind, 'item': item,
            'price': price, 'facts': facts, 'limit': LIMITS.get(category, 400)}


def template(context):
    category, kind, item = context['category'], context['kind'], context['item']
    lead = f"{VERBS[kind]} {item}."
    if category == 'Бизнесы':
        lead = f"{VERBS[kind]} бизнес" + (f": {item}." if item != 'бизнес' else '.')
    parts = [lead]
    if context['subcategory']:
        parts.append(('Сфера' if category == 'Бизнесы' else 'Подкатегория') + ': ' + context['subcategory'] + '.')
    if context['price']:
        label = 'Бюджет' if kind == 'buy' else 'Цена аренды' if kind == 'rent' else 'Цена'
        parts.append(f"{label}: {context['price']:,} ₽.".replace(',', ' '))
    # Keep field labels intact when several optional facts are supplied.
    facts = list(context['facts'].items())
    remaining = context['limit'] - len(' '.join(parts)) - sum(len(label) + 4 for label, _ in facts)
    if facts and remaining < len(facts) * 4:
        parts[0] = parts[0][:max(12, len(parts[0]) - (len(facts) * 4 - remaining))].rstrip('. ') + '.'
        remaining = context['limit'] - len(' '.join(parts)) - sum(len(label) + 4 for label, _ in facts)
    values = [value for _, value in facts]
    while sum(map(len, values)) > max(0, remaining) and max(map(len, values), default=0) > 4:
        i = max(range(len(values)), key=lambda index: len(values[index]))
        values[i] = values[i].rstrip('…')[:-2].rstrip() + '…'
    parts.extend(f'{label}: {value}.' for (label, _), value in zip(facts, values))
    result = ' '.join(parts)
    tail = 'Рассмотрю предложения в личных сообщениях.' if kind == 'buy' else 'Подробности в личных сообщениях.'
    return result + (' ' + tail if len(result) + len(tail) + 1 <= context['limit'] else '')


def generate(context):
    return {'description': template(context), 'engine': 'template'}
