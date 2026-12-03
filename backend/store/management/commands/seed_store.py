from decimal import Decimal

from django.core.management.base import BaseCommand

from store.models import Category, Product


class Command(BaseCommand):
    help = 'Create or refresh the starter grocery categories and products.'

    def handle(self, *args, **options):
        catalog = [
            ('fresh-produce', 'Fresh produce', 'Fruit and vegetables, picked with care.', [
                ('alphonso-mangoes', 'Alphonso mangoes', 'Sweet and sun-ripened', '249.00', '299.00', 80, '1 kg'),
                ('farm-avocado', 'Farm fresh avocado', 'Naturally creamy', '129.00', '159.00', 65, '2 pcs'),
                ('organic-strawberries', 'Organic strawberries', 'Picked with care', '149.00', '179.00', 45, '200 g'),
                ('baby-spinach', 'Baby spinach', 'Tender leaves', '39.00', '49.00', 90, '250 g'),
            ]),
            ('dairy-eggs', 'Dairy & eggs', 'Everyday dairy and farm fresh eggs.', [
                ('farm-eggs', 'Farm fresh eggs', 'Free-range and protein rich', '89.00', None, 60, '6 pcs'),
                ('whole-milk', 'Whole milk', 'Creamy and farm fresh', '34.00', None, 100, '500 ml'),
            ]),
            ('bakery', 'Bakery', 'Daily bread and oven-fresh favourites.', [
                ('sourdough-loaf', 'Classic sourdough', 'Slow-fermented and baked fresh', '129.00', None, 25, '1 loaf'),
            ]),
            ('pantry', 'Pantry', 'Kitchen staples for good everyday meals.', [
                ('basmati-rice', 'Aged basmati rice', 'Long grain and aromatic', '199.00', None, 70, '1 kg'),
            ]),
            ('home-care', 'Home & personal care', 'Thoughtful essentials for your home.', [
                ('dishwash-liquid', 'Plant-based dish wash', 'Gentle on hands, tough on grease', '149.00', None, 40, '500 ml'),
            ]),
            ('snacks', 'Snacks', 'A little something for snack time.', [
                ('dark-chocolate', 'Dark chocolate bites', 'Rich cocoa, little moments', '99.00', None, 50, '100 g'),
            ]),
        ]
        category_count = product_count = 0
        for category_slug, category_name, description, products in catalog:
            category, _ = Category.objects.update_or_create(
                slug=category_slug,
                defaults={'name': category_name, 'description': description, 'is_active': True},
            )
            category_count += 1
            for slug, name, detail, price, discount, stock, unit in products:
                Product.objects.update_or_create(
                    slug=slug,
                    defaults={
                        'category': category, 'name': name, 'description': detail,
                        'price': Decimal(price),
                        'discount_price': Decimal(discount) if discount else None,
                        'stock_quantity': stock, 'unit': unit, 'is_active': True,
                    },
                )
                product_count += 1
        self.stdout.write(self.style.SUCCESS(f'Seeded {category_count} categories and {product_count} products.'))
