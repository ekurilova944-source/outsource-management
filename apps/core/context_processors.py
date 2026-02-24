from django.conf import settings

def site_settings(request):
    """
    Контекстный процессор для передачи общих настроек сайта в шаблоны
    """
    return {
        'site_name': 'Аутсорс-менеджер',
        'site_version': '1.0.0',
        'DEBUG': settings.DEBUG,
    }
