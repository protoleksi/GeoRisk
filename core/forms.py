from django import forms

from core.models import WatchZone
from core.services.reports import DEFAULT_ORDERING
from core.services.risk_calculator import RiskCalculator

ORDERING_CHOICES = (
    ('-created_at', 'Сначала новые'),
    ('created_at', 'Сначала старые'),
    ('-risk_index', 'Индекс: по убыванию'),
    ('risk_index', 'Индекс: по возрастанию'),
    ('-max_magnitude', 'Макс. магнитуда: по убыванию'),
    ('max_magnitude', 'Макс. магнитуда: по возрастанию'),
)

RISK_LEVEL_CHOICES = [
    ('', 'Все уровни'),
    *RiskCalculator.LEVEL_LABELS.items(),
]


class WatchZoneForm(forms.ModelForm):
    class Meta:
        model = WatchZone
        fields = (
            'name',
            'latitude',
            'longitude',
            'radius_km',
            'min_magnitude',
            'days_back',
        )
        labels = {
            'name': 'Название зоны',
            'latitude': 'Широта',
            'longitude': 'Долгота',
            'radius_km': 'Радиус (км)',
            'min_magnitude': 'Минимальная магнитуда',
            'days_back': 'Глубина анализа (дней)',
        }
        help_texts = {
            'name': 'Например: Камчатка или Токио.',
            'latitude': 'От -90 до 90 градусов.',
            'longitude': 'От -180 до 180 градусов.',
            'radius_km': 'От 1 до 2000 км.',
            'min_magnitude': 'От 0 до 10.',
            'days_back': 'От 1 до 90 дней.',
        }
        widgets = {
            'latitude': forms.NumberInput(attrs={'step': '0.0001'}),
            'longitude': forms.NumberInput(attrs={'step': '0.0001'}),
            'radius_km': forms.NumberInput(attrs={'step': '1'}),
            'min_magnitude': forms.NumberInput(attrs={'step': '0.1'}),
            'days_back': forms.NumberInput(attrs={'step': '1'}),
        }

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if not name:
            raise forms.ValidationError('Введите название зоны.')
        return name


class ReportFilterForm(forms.Form):
    risk_level = forms.ChoiceField(
        label='Уровень риска',
        choices=RISK_LEVEL_CHOICES,
        required=False,
    )
    ordering = forms.ChoiceField(
        label='Сортировка',
        choices=ORDERING_CHOICES,
        required=False,
        initial=DEFAULT_ORDERING,
    )
