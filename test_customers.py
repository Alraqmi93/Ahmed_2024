import unittest

from customers import customer_summary, normalize_phone


class CustomersTest(unittest.TestCase):
    def test_oman_and_international_phone_formats(self):
        for value in ('9123 4567', '+968 (9123)-4567', '00968 91234567',
                      '96891234567', '٩١٢٣٤٥٦٧', '\u200f۹۱۲۳۴۵۶۷'):
            with self.subTest(value=value):
                self.assertEqual(normalize_phone(value), '+96891234567')
        self.assertEqual(normalize_phone('00971 50 1234567'), '+971501234567')
        self.assertIsNone(normalize_phone(''))
        self.assertIsNone(normalize_phone('Call 91234567 or 99887766'))

    def test_existing_orders_group_by_phone_and_only_paid_totals_count(self):
        def order(id, phone, name, status, total):
            return dict(id=id, phone=phone, customer=name, status=status, total=total)

        orders = [
            order(1, '91234567', 'Old name', 'completed', 3500),
            order(7, '0096891234567', 'Latest name', 'paid', 2000),
            order(4, '+96891234567', 'Old name', 'confirmed', 9000),
            order(5, '٩١٢٣٤٥٦٧', 'Old name', 'cancelled', 6000),
            order(6, '91234568', 'Latest name', 'new', 5000),
            order(8, '', 'No phone', 'completed', 5000),
        ]
        first, second = customer_summary(orders)
        self.assertEqual(first, dict(phone='+96891234567', name='Latest name',
                                     order_ids=[7, 5, 4, 1], paid_orders=2, spent=5500))
        self.assertEqual((second['phone'], second['order_ids'], second['spent']),
                         ('+96891234568', [6], 0))
        orders[1]['status'] = 'cancelled'
        self.assertEqual(customer_summary(orders)[0]['spent'], 3500)
