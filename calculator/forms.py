from django import forms
from .models import Calculation, SystemSetting

class CalculationForm(forms.ModelForm):
    class Meta:
        model = Calculation
        fields = ['name', 'period', 'income', 'expenses']
        labels = {
            'name': 'Название расчета',
            'period': 'Период',
            'income': 'Доходы (руб)',
            'expenses': 'Расходы (руб)',
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например: Расчет для ООО "Ромашка"'}),
            'period': forms.Select(attrs={'class': 'form-control'}),
            'income': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
            'expenses': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}),
        }

class SystemSettingsForm(forms.Form):
    usn_6_rate = forms.DecimalField(label="УСН 6% ставка", max_digits=5, decimal_places=2, initial=6.00, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    usn_15_rate = forms.DecimalField(label="УСН 15% ставка", max_digits=5, decimal_places=2, initial=15.00, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    vat_rate = forms.DecimalField(label="НДС ставка", max_digits=5, decimal_places=2, initial=20.00, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    profit_tax_rate = forms.DecimalField(label="Налог на прибыль ставка", max_digits=5, decimal_places=2, initial=20.00, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    usn_limit_income = forms.DecimalField(label="Лимит дохода для УСН", max_digits=15, decimal_places=2, initial=200000000, widget=forms.NumberInput(attrs={'class': 'form-control'}))