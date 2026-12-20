import unittest

import listing_description as ld


class DescriptionTests(unittest.TestCase):
    def business(self, **overrides):
        data = dict(category='Бизнесы', subcategory='АЗС', kind='sell', item='АЗС №12', price=1200000,
                    facts={'location': 'Батырево', 'income': '100000', 'expenses': '25000', 'tuning': 'чужое'})
        data.update(overrides)
        return ld.prepare(data, ld.SUBJECTS, {'Аксессуары': ['Очки', 'Маски']})

    def test_local_business_description(self):
        context = self.business()
        result = ld.generate(context)
        self.assertEqual(result['engine'], 'template')
        for value in ('Продам бизнес', 'АЗС №12', 'Батырево', '100000', '25000'):
            self.assertIn(value, result['description'])
        self.assertNotIn('чужое', result['description'])

    def test_category_switch(self):
        context = self.business(category='Аксессуары', subcategory='Очки', item='Очки', kind='buy')
        result = ld.generate(context)
        self.assertTrue(result['description'].startswith('Куплю Очки'))
        self.assertNotIn('Батырево', result['description'])

    def test_long_form_has_all_labels(self):
        facts = {key: 'Очень длинное значение поля '*5 for key in ld.FACTS['Бизнесы']}
        context = self.business(item='Длинное название бизнеса '*5, facts=facts)
        text = ld.template(context)
        self.assertLessEqual(len(text), context['limit'])
        for label in ld.FACTS['Бизнесы'].values():
            self.assertIn(label + ':', text)

    def test_invalid_category_intent(self):
        with self.assertRaises(ValueError):
            self.business(category='Аксессуары', subcategory='АЗС')
        with self.assertRaises(ValueError):
            self.business(kind='rent')
        buy = self.business(kind='buy')
        self.assertEqual(buy['facts'], {'Местоположение': 'Батырево'})
