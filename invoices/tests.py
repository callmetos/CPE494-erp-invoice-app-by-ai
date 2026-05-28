import re
from decimal import Decimal
from datetime import date

from django.test import TestCase
from django.urls import reverse

from customers.models import Customer
from products.models import Product
from .models import Invoice, InvoiceLine


class InvoiceAppTests(TestCase):

    def setUp(self):
        self.customer = Customer.objects.create(code='CUST-001', name='Acme Co.', phone='081-1111111')
        self.customer2 = Customer.objects.create(code='CUST-002', name='Beta Ltd.')
        self.product_paper = Product.objects.create(code='P-A4-80G', name='A4 Paper 80gsm', unit_price=Decimal('165.00'), unit='Ream')
        self.product_pen = Product.objects.create(code='P-PEN-BLK', name='Ballpoint Pen Black', unit_price=Decimal('12.00'), unit='Piece')

    # ---------- Model tests ----------

    def test_invoice_code_auto_generated(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        self.assertTrue(inv.code.startswith('SINV-26-'))
        self.assertEqual(inv.code, 'SINV-26-000001')

    def test_invoice_code_sequence_increments(self):
        Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        inv2 = Invoice.objects.create(doc_date=date(2026, 5, 29), customer=self.customer)
        self.assertEqual(inv2.code, 'SINV-26-000002')

    def test_invoice_totals_subtotal_vat_total(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer, vat_percent=Decimal('7.00'))
        InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('2.00'), unit_price=Decimal('165.00'))
        InvoiceLine.objects.create(invoice=inv, product=self.product_pen, qty=Decimal('5.00'), unit_price=Decimal('12.00'))
        # 2*165 + 5*12 = 330 + 60 = 390
        self.assertEqual(inv.subtotal, Decimal('390.00'))
        # VAT = 390 * 7 / 100 = 27.30
        self.assertEqual(inv.vat_amount, Decimal('27.30'))
        # Total = 390 + 27.30 = 417.30
        self.assertEqual(inv.total, Decimal('417.30'))

    def test_invoice_line_total_computed(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        line = InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('3.00'), unit_price=Decimal('100.00'))
        self.assertEqual(line.line_total, Decimal('300.00'))

    # ---------- List view ----------

    def test_invoice_list_renders(self):
        response = self.client.get(reverse('invoices:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invoices')
        self.assertContains(response, '<th>Code</th>')
        self.assertContains(response, '<th>Customer</th>')

    def test_invoice_list_empty_state(self):
        response = self.client.get(reverse('invoices:list'))
        self.assertContains(response, 'No invoices yet.')

    def test_invoice_list_shows_saved_invoice(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('2.00'), unit_price=Decimal('165.00'))
        response = self.client.get(reverse('invoices:list'))
        self.assertContains(response, inv.code)
        self.assertContains(response, 'CUST-001')
        self.assertContains(response, '330.00')  # subtotal

    def test_invoice_list_close_button_returns_to_landing(self):
        response = self.client.get(reverse('invoices:list'))
        self.assertRegex(
            response.content.decode(),
            f'<a[^>]+href="{re.escape(reverse("core:landing"))}"[^>]+title="Close"'
        )

    # ---------- Form view ----------

    def test_invoice_form_renders_all_sections(self):
        response = self.client.get(reverse('invoices:create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'New Invoice')
        self.assertContains(response, 'name="doc_date"')
        self.assertContains(response, 'name="customer"')
        self.assertContains(response, 'name="vat_percent"')
        self.assertContains(response, 'Line Items')

    def test_invoice_form_has_lov_pickers(self):
        """Form must contain LoV trigger buttons for customer and product."""
        response = self.client.get(reverse('invoices:create'))
        content = response.content.decode()
        self.assertIn('customerLovModal', content)
        self.assertIn('productLovModal', content)
        self.assertIn('pick-product-btn', content)

    def test_invoice_form_includes_formset_management(self):
        """Inline formset management form must be present."""
        response = self.client.get(reverse('invoices:create'))
        self.assertContains(response, 'id="id_lines-TOTAL_FORMS"')
        self.assertContains(response, 'id="id_lines-INITIAL_FORMS"')

    def test_invoice_form_loads_customers_and_products_json(self):
        Customer.objects.create(code='CUST-003', name='Gamma Inc.')
        Product.objects.create(code='P-NEW', name='New Product', unit_price=Decimal('99.00'))
        response = self.client.get(reverse('invoices:create'))
        self.assertContains(response, 'CUST-001')
        self.assertContains(response, 'CUST-003')
        self.assertContains(response, 'P-A4-80G')
        self.assertContains(response, 'P-NEW')

    def test_invoice_form_has_close_button(self):
        response = self.client.get(reverse('invoices:create'))
        self.assertRegex(
            response.content.decode(),
            f'<a[^>]+href="{re.escape(reverse("invoices:list"))}"[^>]+title="Close"'
        )

    # ---------- Create + lines (POST) ----------

    def _line_post_data(self, total_forms=1, initial=0, lines=None):
        data = {
            'lines-TOTAL_FORMS': str(total_forms),
            'lines-INITIAL_FORMS': str(initial),
            'lines-MIN_NUM_FORMS': '0',
            'lines-MAX_NUM_FORMS': '1000',
        }
        for i, line in enumerate(lines or []):
            data[f'lines-{i}-product'] = str(line.get('product'))
            data[f'lines-{i}-qty'] = str(line.get('qty'))
            data[f'lines-{i}-unit_price'] = str(line.get('unit_price'))
            if line.get('id'):
                data[f'lines-{i}-id'] = str(line['id'])
            if line.get('DELETE'):
                data[f'lines-{i}-DELETE'] = 'on'
        return data

    def test_invoice_create_with_lines_redirects_and_saves(self):
        data = {
            'doc_date': '2026-05-28',
            'customer': str(self.customer.id),
            'vat_percent': '7',
            'notes': 'Initial test invoice',
            **self._line_post_data(total_forms=2, lines=[
                {'product': self.product_paper.id, 'qty': '2', 'unit_price': '165.00'},
                {'product': self.product_pen.id, 'qty': '5', 'unit_price': '12.00'},
            ]),
        }
        response = self.client.post(reverse('invoices:create'), data=data)
        self.assertEqual(Invoice.objects.count(), 1)
        inv = Invoice.objects.first()
        self.assertRedirects(response, reverse('invoices:edit', args=[inv.id]))
        self.assertEqual(inv.lines.count(), 2)
        self.assertEqual(inv.subtotal, Decimal('390.00'))

    def test_invoice_create_save_flash(self):
        data = {
            'doc_date': '2026-05-28',
            'customer': str(self.customer.id),
            'vat_percent': '7',
            'notes': '',
            **self._line_post_data(total_forms=1, lines=[
                {'product': self.product_paper.id, 'qty': '1', 'unit_price': '165.00'},
            ]),
        }
        response = self.client.post(reverse('invoices:create'), data=data, follow=True)
        self.assertContains(response, 'Saving... Save successful')

    def test_invoice_create_invalid_re_renders(self):
        # Missing customer
        data = {
            'doc_date': '2026-05-28',
            'customer': '',
            'vat_percent': '7',
            'notes': '',
            **self._line_post_data(total_forms=0, initial=0),
        }
        response = self.client.post(reverse('invoices:create'), data=data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Invoice.objects.count(), 0)

    # ---------- Edit ----------

    def test_invoice_edit_loads_existing(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('2.00'), unit_price=Decimal('165.00'))
        response = self.client.get(reverse('invoices:edit', args=[inv.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, inv.code)
        self.assertContains(response, f'value="{self.product_paper.id}"')

    def test_invoice_edit_persists_changes_and_adds_line(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        line1 = InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('1.00'), unit_price=Decimal('165.00'))

        data = {
            'doc_date': '2026-05-28',
            'customer': str(self.customer.id),
            'vat_percent': '7',
            'notes': 'edited',
            **self._line_post_data(total_forms=2, initial=1, lines=[
                {'id': line1.id, 'product': self.product_paper.id, 'qty': '3', 'unit_price': '165.00'},
                {'product': self.product_pen.id, 'qty': '10', 'unit_price': '12.00'},
            ]),
        }
        response = self.client.post(reverse('invoices:edit', args=[inv.id]), data=data)
        self.assertRedirects(response, reverse('invoices:edit', args=[inv.id]))
        inv.refresh_from_db()
        self.assertEqual(inv.lines.count(), 2)
        line1.refresh_from_db()
        self.assertEqual(line1.qty, Decimal('3.00'))

    def test_invoice_edit_can_delete_line(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        line1 = InvoiceLine.objects.create(invoice=inv, product=self.product_paper, qty=Decimal('1.00'), unit_price=Decimal('165.00'))

        data = {
            'doc_date': '2026-05-28',
            'customer': str(self.customer.id),
            'vat_percent': '7',
            'notes': '',
            **self._line_post_data(total_forms=1, initial=1, lines=[
                {'id': line1.id, 'product': self.product_paper.id, 'qty': '1', 'unit_price': '165.00', 'DELETE': True},
            ]),
        }
        self.client.post(reverse('invoices:edit', args=[inv.id]), data=data)
        inv.refresh_from_db()
        self.assertEqual(inv.lines.count(), 0)

    # ---------- Delete ----------

    def test_invoice_delete_removes_record(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        response = self.client.post(reverse('invoices:delete', args=[inv.id]))
        self.assertRedirects(response, reverse('invoices:list'))
        self.assertFalse(Invoice.objects.filter(pk=inv.id).exists())

    def test_invoice_delete_get_returns_405(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        response = self.client.get(reverse('invoices:delete', args=[inv.id]))
        self.assertEqual(response.status_code, 405)

    # ---------- LoV lookup endpoints ----------

    def test_customer_lookup_returns_json(self):
        response = self.client.get(reverse('invoices:customer_lookup'), {'id': self.customer.id})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['code'], 'CUST-001')
        self.assertEqual(body['name'], 'Acme Co.')

    def test_product_lookup_returns_json(self):
        response = self.client.get(reverse('invoices:product_lookup'), {'id': self.product_paper.id})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['code'], 'P-A4-80G')
        self.assertEqual(body['unit_price'], '165.00')

    def test_customer_lookup_404_for_unknown(self):
        response = self.client.get(reverse('invoices:customer_lookup'), {'id': 99999})
        self.assertEqual(response.status_code, 404)

    # ---------- No Thai ----------

    def test_no_thai_in_invoice_pages(self):
        inv = Invoice.objects.create(doc_date=date(2026, 5, 28), customer=self.customer)
        thai = re.compile(r'[฀-๿]')
        for url in [reverse('invoices:list'), reverse('invoices:create'), reverse('invoices:edit', args=[inv.id])]:
            with self.subTest(url=url):
                content = self.client.get(url).content.decode('utf-8')
                self.assertIsNone(thai.search(content))
