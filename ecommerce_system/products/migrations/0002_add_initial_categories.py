from django.db import migrations

def create_initial_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    categories = [
        {
            'name': '水果',
            'description': '新鲜水果和干果'
        },
        {
            'name': '蔬菜',
            'description': '新鲜蔬菜和菌菇'
        },
        {
            'name': '肉类',
            'description': '生鲜肉类和禽类'
        },
        {
            'name': '海鲜',
            'description': '海鲜水产和河鲜'
        },
        {
            'name': '零食',
            'description': '休闲零食和糖果'
        },
        {
            'name': '饮料',
            'description': '各类饮品和酒水'
        }
    ]
    
    for category_data in categories:
        Category.objects.get_or_create(
            name=category_data['name'],
            defaults={'description': category_data['description']}
        )

def remove_initial_categories(apps, schema_editor):
    Category = apps.get_model('products', 'Category')
    Category.objects.all().delete()

class Migration(migrations.Migration):
    dependencies = [
        ('products', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_initial_categories, remove_initial_categories),
    ] 