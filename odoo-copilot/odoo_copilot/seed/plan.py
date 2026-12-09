"""The demo business for one reset day, as plain data (R-060 to R-063).

``generate(reset_day)`` returns the records the reset job writes into
``oc_demo`` after the template is restored. It reads nothing from outside
this package and calls no model (R-060, R-062).

- **Repeatable (R-060).** The random generator has one fixed seed, so the
  same reset day always gives the same records. Every draw goes through
  ``random.Random.random()``, whose sequence Python keeps across versions;
  ``randint``, ``choice`` and ``sample`` are not promised to. A test pins a
  digest of the business for one reset day, so any change to it fails
  loudly.
- **Money in cents, quantities in whole units.** No float reaches a total;
  the module that writes into Odoo formats them at the JSON-2 boundary
  (C-008, C008-9: at most 2 decimals).
- **Dates move with the reset day (R-061).** Every date is an offset in days
  from the reset day, and the offsets do not depend on the day. So the same
  invoice is overdue by the same number of days after every reset.
- **A year of business (R-063).** Customers, suppliers and products; sales
  orders in every one of the 12 months before the reset day, the latest
  ones still quotations; purchase orders; customer invoices, some paid,
  some not yet due, some overdue; deliveries and receipts, which are the
  stock moves.
- **Fixed external ids (R-093).** Every partner, product and order has one
  in the namespace ``__odoo_copilot__``, so ids stay the same across
  resets. An invoice is found through its order's.

Field names follow Odoo 20.0's models; the module that writes the plan
into Odoo maps them onto JSON-2 calls.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta

from . import names

NAMESPACE = "__odoo_copilot__"
SEED = 20261209  # fixed: the plan depends on the reset day only through dates
DAYS = 365  # the business covers the 12 months before the reset day

PAYMENT_TERM_DAYS = 30
QUOTATION_DAYS = 10  # orders this recent are still quotations
DELIVERY_DAYS = 2  # a confirmed order ships this many days later
RECEIPT_DAYS = 6  # a purchase order arrives this many days later


def xml_id(name: str) -> str:
    return f"{NAMESPACE}.{name}"


@dataclass(frozen=True)
class Partner:
    xml_id: str
    name: str
    is_company: bool
    email: str
    city: str
    country_code: str
    customer: bool
    supplier: bool


@dataclass(frozen=True)
class Product:
    xml_id: str
    name: str
    default_code: str
    is_storable: bool
    standard_price_cents: int
    list_price_cents: int


@dataclass(frozen=True)
class Line:
    product: str  # the product's external id
    quantity: int
    price_unit_cents: int


@dataclass(frozen=True)
class Invoice:
    """A sales order's invoice. It has no external id of its own: Odoo's
    ``load`` cannot give one to a record it did not create, and the invoice
    is made from its order. It is found through its order's."""

    invoice_date: date
    invoice_date_due: date
    paid_on: date | None


@dataclass(frozen=True)
class SaleOrder:
    xml_id: str
    customer: str
    date_order: date
    lines: tuple[Line, ...]
    confirmed: bool
    delivered_on: date | None
    invoice: Invoice | None


@dataclass(frozen=True)
class PurchaseOrder:
    xml_id: str
    supplier: str
    date_order: date
    lines: tuple[Line, ...]
    received_on: date | None


@dataclass(frozen=True)
class Business:
    reset_day: date
    partners: tuple[Partner, ...]
    products: tuple[Product, ...]
    sale_orders: tuple[SaleOrder, ...]
    purchase_orders: tuple[PurchaseOrder, ...]

    @property
    def customers(self) -> tuple[Partner, ...]:
        return tuple(p for p in self.partners if p.customer)

    @property
    def suppliers(self) -> tuple[Partner, ...]:
        return tuple(p for p in self.partners if p.supplier)

    @property
    def invoices(self) -> tuple[Invoice, ...]:
        return tuple(o.invoice for o in self.sale_orders if o.invoice is not None)

    def overdue(self) -> tuple[Invoice, ...]:
        return tuple(
            i for i in self.invoices if i.paid_on is None and i.invoice_date_due < self.reset_day
        )

    def stock_moves(self) -> int:
        """One move per goods line of each delivery and receipt done."""
        storable = {p.xml_id for p in self.products if p.is_storable}
        moves = 0
        for order in self.sale_orders:
            if order.delivered_on is not None:
                moves += sum(1 for line in order.lines if line.product in storable)
        for order in self.purchase_orders:
            if order.received_on is not None:
                moves += sum(1 for line in order.lines if line.product in storable)
        return moves


class _Draws:
    """Random draws built on ``random()`` only, stable across Python versions."""

    def __init__(self, seed: int) -> None:
        self._rng = random.Random(seed)

    def random(self) -> float:
        return self._rng.random()

    def randint(self, low: int, high: int) -> int:
        return low + int(self._rng.random() * (high - low + 1))

    def choice(self, items):
        return items[self.randint(0, len(items) - 1)]

    def sample(self, items, k: int) -> list:
        pool = list(items)
        for i in range(k):
            j = self.randint(i, len(pool) - 1)
            pool[i], pool[j] = pool[j], pool[i]
        return pool[:k]


def _partners() -> tuple[Partner, ...]:
    partners = []
    number = 0
    for word in names.CUSTOMER_WORDS:
        for kind in names.CUSTOMER_KINDS[:2]:
            number += 1
            town, country = names.TOWNS[number % len(names.TOWNS)]
            slug = word.lower()
            partners.append(
                Partner(
                    xml_id=xml_id(f"customer_{number:03d}"),
                    name=f"{word} {kind}",
                    is_company=True,
                    email=f"orders@{slug}-{kind.split()[0].lower()}.example",
                    city=town,
                    country_code=country,
                    customer=True,
                    supplier=False,
                )
            )
    for number, (name, _what) in enumerate(names.SUPPLIERS, start=1):
        town, country = names.TOWNS[(number * 2) % len(names.TOWNS)]
        slug = name.split()[0].lower()
        partners.append(
            Partner(
                xml_id=xml_id(f"supplier_{number:03d}"),
                name=name,
                is_company=True,
                email=f"sales@{slug}.example",
                city=town,
                country_code=country,
                customer=False,
                supplier=True,
            )
        )
    return tuple(partners)


def _products() -> tuple[Product, ...]:
    return tuple(
        Product(
            xml_id=xml_id(f"product_{code.lower().replace('-', '_')}"),
            name=name,
            default_code=code,
            is_storable=code not in names.SERVICES,
            standard_price_cents=cost,
            list_price_cents=price,
        )
        for name, code, cost, price in names.PRODUCTS
    )


def _lines(rng: _Draws, products: tuple[Product, ...], *, buying: bool) -> tuple[Line, ...]:
    pool = [p for p in products if p.is_storable] if buying else list(products)
    chosen = rng.sample(pool, k=rng.randint(1, min(4, len(pool))))
    lines = []
    for product in chosen:
        quantity = rng.randint(2, 40) if buying else rng.randint(1, 12)
        price = product.standard_price_cents if buying else product.list_price_cents
        lines.append(Line(product=product.xml_id, quantity=quantity, price_unit_cents=price))
    return tuple(lines)


def generate(reset_day: date) -> Business:
    """The business for ``reset_day`` (a date in UTC)."""
    rng = _Draws(SEED)
    partners = _partners()
    products = _products()
    customers = [p for p in partners if p.customer]
    suppliers = [p for p in partners if p.supplier]
    sellable = tuple(p for p in products if p.list_price_cents > 0)

    def day(offset: int) -> date:
        return reset_day - timedelta(days=offset)

    sale_orders = []
    number = 0
    # Ten orders in each 30-day slice going back from the reset day, so every
    # one of the 12 months has orders whatever the reset day is.
    for month in range(12):
        for _ in range(10):
            number += 1
            offset = month * 30 + rng.randint(0, 29) + 1
            customer = rng.choice(customers)
            lines = _lines(rng, sellable, buying=False)
            confirmed = offset > QUOTATION_DAYS
            delivered_on = day(offset - DELIVERY_DAYS) if confirmed else None
            invoice = None
            if confirmed:
                invoice_date = day(offset - DELIVERY_DAYS)
                due = invoice_date + timedelta(days=PAYMENT_TERM_DAYS)
                paid_on = None
                if due < reset_day and rng.random() < 0.85:
                    paid_on = min(due + timedelta(days=rng.randint(-20, 10)), day(1))
                    paid_on = max(paid_on, invoice_date)
                invoice = Invoice(
                    invoice_date=invoice_date,
                    invoice_date_due=due,
                    paid_on=paid_on,
                )
            sale_orders.append(
                SaleOrder(
                    xml_id=xml_id(f"sale_{number:04d}"),
                    customer=customer.xml_id,
                    date_order=day(offset),
                    lines=lines,
                    confirmed=confirmed,
                    delivered_on=delivered_on,
                    invoice=invoice,
                )
            )

    purchase_orders = []
    number = 0
    for month in range(12):
        for _ in range(3):
            number += 1
            offset = month * 30 + rng.randint(0, 29) + 1
            supplier = rng.choice(suppliers)
            received = offset > RECEIPT_DAYS
            purchase_orders.append(
                PurchaseOrder(
                    xml_id=xml_id(f"purchase_{number:04d}"),
                    supplier=supplier.xml_id,
                    date_order=day(offset),
                    lines=_lines(rng, products, buying=True),
                    received_on=day(offset - RECEIPT_DAYS) if received else None,
                )
            )

    order = lambda o: (o.date_order, o.xml_id)  # noqa: E731
    return Business(
        reset_day=reset_day,
        partners=partners,
        products=products,
        sale_orders=tuple(sorted(sale_orders, key=order)),
        purchase_orders=tuple(sorted(purchase_orders, key=order)),
    )
