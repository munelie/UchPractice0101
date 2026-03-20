from django.db import models
from django.contrib.auth.models import User

class Calculation(models.Model):
    PERIOD_CHOICES = [
        ('month', 'Месяц'),
        ('quarter', 'Квартал'),
        ('year', 'Год'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    name = models.CharField("Название расчета", max_length=200)
    period = models.CharField("Период", max_length=10, choices=PERIOD_CHOICES)
    income = models.DecimalField("Доходы", max_digits=15, decimal_places=2)
    expenses = models.DecimalField("Расходы", max_digits=15, decimal_places=2)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    is_favorite = models.BooleanField("В избранном", default=False)
    
    def __str__(self):
        return f"{self.name} - {self.created_at}"
    
    class Meta:
        verbose_name = "Расчет"
        verbose_name_plural = "Расчеты"

class CalculationResult(models.Model):
    calculation = models.OneToOneField(Calculation, on_delete=models.CASCADE, related_name='result', verbose_name="Расчет")
    usn_6 = models.DecimalField("УСН 6%", max_digits=15, decimal_places=2, null=True, blank=True)
    usn_15 = models.DecimalField("УСН 15%", max_digits=15, decimal_places=2, null=True, blank=True)
    osn_nds = models.DecimalField("НДС (ОСН)", max_digits=15, decimal_places=2, null=True, blank=True)
    osn_profit = models.DecimalField("Налог на прибыль (ОСН)", max_digits=15, decimal_places=2, null=True, blank=True)
    osn_total = models.DecimalField("Всего ОСН", max_digits=15, decimal_places=2, null=True, blank=True)
    tax_burden_usn6 = models.DecimalField("Нагрузка УСН 6%", max_digits=5, decimal_places=2, null=True, blank=True)
    tax_burden_usn15 = models.DecimalField("Нагрузка УСН 15%", max_digits=5, decimal_places=2, null=True, blank=True)
    tax_burden_osn = models.DecimalField("Нагрузка ОСН", max_digits=5, decimal_places=2, null=True, blank=True)
    recommended = models.CharField("Рекомендуемый режим", max_length=20, blank=True)
    
    def __str__(self):
        return f"Результаты для {self.calculation.name}"
    
    class Meta:
        verbose_name = "Результат расчета"
        verbose_name_plural = "Результаты расчетов"

class SystemSetting(models.Model):
    setting_key = models.CharField("Ключ", max_length=100, unique=True)
    setting_value = models.CharField("Значение", max_length=500)
    description = models.CharField("Описание", max_length=255, blank=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)
    
    def __str__(self):
        return f"{self.setting_key} = {self.setting_value}"
    
    class Meta:
        verbose_name = "Настройка системы"
        verbose_name_plural = "Настройки системы"

class AuditLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Пользователь")
    action = models.CharField("Действие", max_length=100)
    entity = models.CharField("Объект", max_length=100, blank=True)
    entity_id = models.IntegerField("ID объекта", null=True, blank=True)
    details = models.TextField("Детали", blank=True)
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    created_at = models.DateTimeField("Дата и время", auto_now_add=True)
    
    def __str__(self):
        return f"{self.created_at} - {self.user} - {self.action}"
    
    class Meta:
        verbose_name = "Лог действия"
        verbose_name_plural = "Логи действий"