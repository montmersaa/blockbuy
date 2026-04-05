from django.core.management.base import BaseCommand
from products.models import Category

CATEGORIES = [
    {'name': 'Smartphones',  'slug': 'smartphones',  'icon': '📱', 'description': 'Latest smartphones from top brands'},
    {'name': 'Laptops',      'slug': 'laptops',      'icon': '💻', 'description': 'Powerful laptops for work and gaming'},
    {'name': 'Tablets',      'slug': 'tablets',      'icon': '📟', 'description': 'Tablets for productivity and entertainment'},
    {'name': 'Accessories',  'slug': 'accessories',  'icon': '🎧', 'description': 'Cases, cables, chargers and more'},
    {'name': 'Audio',        'slug': 'audio',        'icon': '🔊', 'description': 'Headphones, speakers and earbuds'},
    {'name': 'Cameras',      'slug': 'cameras',      'icon': '📷', 'description': 'DSLRs, mirrorless and action cameras'},
    {'name': 'Gaming',       'slug': 'gaming',       'icon': '🎮', 'description': 'Consoles, controllers and games'},
    {'name': 'Smart Home',   'slug': 'smart-home',   'icon': '🏠', 'description': 'Smart speakers, lights and devices'},
]

class Command(BaseCommand):
    help = 'Seed default product categories'

    def handle(self, *args, **kwargs):
        created = 0
        for cat in CATEGORIES:
            obj, was_created = Category.objects.get_or_create(
                slug=cat['slug'],
                defaults={
                    'name': cat['name'],
                    'icon': cat['icon'],
                    'description': cat['description'],
                }
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  Created: {obj.name}'))
            else:
                # Update icon if missing
                if not obj.icon:
                    obj.icon = cat['icon']
                    obj.save()
                self.stdout.write(f'  Already exists: {obj.name}')
        self.stdout.write(self.style.SUCCESS(f'\nDone — {created} new categories created.'))
