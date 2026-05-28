from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone

from customers.models import Customer
from products.models import Product


class Invoice(models.Model):
    code = models.CharField(max_length=32, unique=True, blank=True)
    doc_date = models.DateField(default=timezone.now)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='invoices')
    vat_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('7.00'))
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-doc_date', '-id']

    def __str__(self):
        return f"{self.code} - {self.customer.code}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self._generate_code()
        super().save(*args, **kwargs)

    def _generate_code(self) -> str:
        year_yy = (self.doc_date.year if self.doc_date else timezone.now().date().year) % 100
        prefix = f"SINV-{year_yy:02d}-"
        with transaction.atomic():
            last = (
                Invoice.objects.select_for_update()
                .filter(code__startswith=prefix)
                .order_by('-code')
                .first()
            )
            next_seq = 1
            if last and last.code.startswith(prefix):
                try:
                    next_seq = int(last.code[len(prefix):]) + 1
                except ValueError:
                    next_seq = 1
        return f"{prefix}{next_seq:06d}"

    @property
    def subtotal(self) -> Decimal:
        return sum((line.line_total for line in self.lines.all()), Decimal('0.00'))

    @property
    def vat_amount(self) -> Decimal:
        return (self.subtotal * self.vat_percent / Decimal('100')).quantize(Decimal('0.01'))

    @property
    def total(self) -> Decimal:
        return (self.subtotal + self.vat_amount).quantize(Decimal('0.01'))


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    qty = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('1.00'))
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.product.code} x {self.qty}"

    @property
    def line_total(self) -> Decimal:
        return (self.qty * self.unit_price).quantize(Decimal('0.01'))
