import re
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.db.models import DecimalField, TextField

from .models import Product


class ProductAppTests(TestCase):

    def setUp(self):
        self.valid_data = {
            'code': 'P-A4-80G',
            'name': 'A4 Paper 80gsm',
            'description': 'Premium copy paper',
            'unit_price': '165.00',
            'unit': 'Ream',
        }

    def test_product_model_fields(self):
        field_map = {f.name: f for f in Product._meta.get_fields()}
        for name in ['id', 'code', 'name', 'description', 'unit_price', 'unit', 'updated_at']:
            self.assertIn(name, field_map)
        self.assertTrue(field_map['code'].unique)
        self.assertEqual(field_map['code'].max_length, 32)
        self.assertIsInstance(field_map['description'], TextField)
        self.assertIsInstance(field_map['unit_price'], DecimalField)
        self.assertEqual(field_map['unit_price'].max_digits, 12)
        self.assertEqual(field_map['unit_price'].decimal_places, 2)

    def test_product_list_renders(self):
        response = self.client.get(reverse('products:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Products')
        self.assertContains(response, '<th>Code</th>')
        self.assertContains(response, '<th>Name</th>')
        self.assertContains(response, 'Unit Price')
        self.assertContains(response, '<th>Unit</th>')

    def test_product_list_shows_saved_product(self):
        Product.objects.create(code='P-A4-80G', name='A4 Paper 80gsm', unit_price=Decimal('165.00'), unit='Ream')
        response = self.client.get(reverse('products:list'))
        self.assertContains(response, 'P-A4-80G')
        self.assertContains(response, 'A4 Paper 80gsm')
        self.assertContains(response, '165.00')
        self.assertContains(response, 'Ream')

    def test_product_list_empty_state(self):
        response = self.client.get(reverse('products:list'))
        self.assertContains(response, 'No products yet.')

    def test_product_list_edit_link_present(self):
        p = Product.objects.create(code='P-PEN-BLK', name='Ballpoint Pen Black', unit_price=Decimal('12.00'), unit='Piece')
        response = self.client.get(reverse('products:list'))
        self.assertContains(response, reverse('products:edit', args=[p.id]))

    def test_product_list_close_button_returns_to_landing(self):
        response = self.client.get(reverse('products:list'))
        self.assertRegex(
            response.content.decode(),
            f'<a[^>]+href="{re.escape(reverse("core:landing"))}"[^>]+title="Close"'
        )

    def test_product_form_renders_all_fields(self):
        response = self.client.get(reverse('products:create'))
        self.assertEqual(response.status_code, 200)
        for f in ['code', 'name', 'description', 'unit_price', 'unit']:
            self.assertContains(response, f'name="{f}"')

    def test_product_form_required_asterisks(self):
        response = self.client.get(reverse('products:create'))
        content = response.content.decode('utf-8')
        self.assertRegex(content, r'<label for="id_code"[^>]*>Code\s*<span class="text-danger">\*</span></label>')
        self.assertRegex(content, r'<label for="id_name"[^>]*>Name\s*<span class="text-danger">\*</span></label>')

    def test_product_form_has_close_button(self):
        response = self.client.get(reverse('products:create'))
        self.assertRegex(
            response.content.decode(),
            f'<a[^>]+href="{re.escape(reverse("products:list"))}"[^>]+title="Close"'
        )

    def test_product_create_valid_redirects_to_edit(self):
        response = self.client.post(reverse('products:create'), data=self.valid_data)
        self.assertEqual(Product.objects.count(), 1)
        p = Product.objects.first()
        self.assertRedirects(response, reverse('products:edit', args=[p.id]))

    def test_product_create_save_flash_in_messages(self):
        response = self.client.post(reverse('products:create'), data=self.valid_data, follow=True)
        self.assertContains(response, "Saving... Save successful")

    def test_product_create_invalid_re_renders(self):
        bad = self.valid_data.copy()
        bad['code'] = ''
        response = self.client.post(reverse('products:create'), data=bad)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)
        self.assertContains(response, 'invalid-feedback')

    def test_product_code_uniqueness(self):
        Product.objects.create(code='DUPE', name='First')
        response = self.client.post(reverse('products:create'), data={**self.valid_data, 'code': 'DUPE'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.filter(code='DUPE').count(), 1)
        self.assertContains(response, 'Product with this Code already exists.')

    def test_product_edit_loads_existing(self):
        p = Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        response = self.client.get(reverse('products:edit', args=[p.id]))
        self.assertContains(response, f'value="{p.code}"')
        self.assertContains(response, f'value="{p.name}"')

    def test_product_edit_save_persists(self):
        p = Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        updated = {**self.valid_data, 'name': 'A4 Paper 80gsm Premium', 'unit_price': '170.00'}
        response = self.client.post(reverse('products:edit', args=[p.id]), data=updated)
        self.assertRedirects(response, reverse('products:edit', args=[p.id]))
        p.refresh_from_db()
        self.assertEqual(p.name, 'A4 Paper 80gsm Premium')
        self.assertEqual(p.unit_price, Decimal('170.00'))

    def test_product_edit_form_has_delete_button(self):
        p = Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        response = self.client.get(reverse('products:edit', args=[p.id]))
        self.assertContains(response, 'data-action="delete"')
        response_create = self.client.get(reverse('products:create'))
        self.assertNotContains(response_create, 'data-action="delete"')

    def test_product_delete_removes_record(self):
        p = Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        response = self.client.post(reverse('products:delete', args=[p.id]))
        self.assertRedirects(response, reverse('products:list'))
        self.assertFalse(Product.objects.filter(pk=p.id).exists())

    def test_product_delete_get_returns_405(self):
        p = Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        response = self.client.get(reverse('products:delete', args=[p.id]))
        self.assertEqual(response.status_code, 405)

    def test_no_thai_in_product_pages(self):
        Product.objects.create(**{**self.valid_data, 'unit_price': Decimal('165.00')})
        thai = re.compile(r'[฀-๿]')
        for url in [reverse('products:list'), reverse('products:create')]:
            with self.subTest(url=url):
                content = self.client.get(url).content.decode('utf-8')
                self.assertIsNone(thai.search(content))
