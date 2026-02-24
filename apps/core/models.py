from django.db import models

class TimeStampedModel(models.Model):
    """
    Абстрактная базовая модель, добавляющая поля created_at и updated_at.
    """
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        abstract = True