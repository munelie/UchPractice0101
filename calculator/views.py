from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from .models import Calculation, CalculationResult, SystemSetting, AuditLog
from .forms import CalculationForm, SystemSettingsForm
from . import tax_calculator
import json
import io
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import openpyxl
import os

def log_action(request, action, entity='', entity_id=None, details=''):
    AuditLog.objects.create(
        user=request.user if request.user.is_authenticated else None,
        action=action,
        entity=entity,
        entity_id=entity_id,
        details=details,
        ip_address=request.META.get('REMOTE_ADDR')
    )

def login_view(request):
    if request.user.is_authenticated:
        return redirect('calculator')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            log_action(request, 'LOGIN', 'User', user.id, f'Пользователь {user.username} вошел в систему')
            return redirect('calculator')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль')
    
    return render(request, 'calculator/login.html')

def logout_view(request):
    if request.user.is_authenticated:
        log_action(request, 'LOGOUT', 'User', request.user.id, f'Пользователь {request.user.username} вышел из системы')
    logout(request)
    return redirect('login')

@login_required
def calculator_view(request):
    form = CalculationForm(request.POST or None)
    
    if request.method == 'POST' and form.is_valid():
        calculation = form.save(commit=False)
        calculation.user = request.user
        calculation.save()
        
        income = float(calculation.income)
        expenses = float(calculation.expenses)
        
        usn6 = tax_calculator.calculate_usn_6(income)
        usn15 = tax_calculator.calculate_usn_15(income, expenses)
        nds, profit_tax, osn_total = tax_calculator.calculate_osn(income, expenses)
        recommended = tax_calculator.get_recommendation(usn6, usn15, osn_total)
        
        burden_usn6 = tax_calculator.calculate_tax_burden(income, usn6)
        burden_usn15 = tax_calculator.calculate_tax_burden(income, usn15)
        burden_osn = tax_calculator.calculate_tax_burden(income, osn_total)
        
        CalculationResult.objects.create(
            calculation=calculation,
            usn_6=usn6,
            usn_15=usn15,
            osn_nds=nds,
            osn_profit=profit_tax,
            osn_total=osn_total,
            tax_burden_usn6=burden_usn6,
            tax_burden_usn15=burden_usn15,
            tax_burden_osn=burden_osn,
            recommended=recommended
        )
        
        log_action(request, 'CREATE_CALCULATION', 'Calculation', calculation.id, f'Создан расчет {calculation.name}')
        
        return render(request, 'calculator/result.html', {
            'calculation': calculation,
            'usn6': usn6,
            'usn15': usn15,
            'nds': nds,
            'profit_tax': profit_tax,
            'osn_total': osn_total,
            'burden_usn6': burden_usn6,
            'burden_usn15': burden_usn15,
            'burden_osn': burden_osn,
            'recommended': recommended
        })
    
    return render(request, 'calculator/calculator.html', {'form': form})

@login_required
def history_view(request):
    calculations = Calculation.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'calculator/history.html', {'calculations': calculations})

@login_required
def calculation_detail_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    result = calculation.result
    
    log_action(request, 'VIEW_CALCULATION', 'Calculation', calc_id, f'Просмотр расчета {calculation.name}')
    
    return render(request, 'calculator/result.html', {
        'calculation': calculation,
        'usn6': result.usn_6,
        'usn15': result.usn_15,
        'nds': result.osn_nds,
        'profit_tax': result.osn_profit,
        'osn_total': result.osn_total,
        'burden_usn6': result.tax_burden_usn6,
        'burden_usn15': result.tax_burden_usn15,
        'burden_osn': result.tax_burden_osn,
        'recommended': result.recommended
    })

@login_required
def add_favorite_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    calculation.is_favorite = True
    calculation.save()
    log_action(request, 'ADD_FAVORITE', 'Calculation', calc_id, f'Добавлен в избранное: {calculation.name}')
    return redirect('history')

@login_required
def remove_favorite_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    calculation.is_favorite = False
    calculation.save()
    log_action(request, 'REMOVE_FAVORITE', 'Calculation', calc_id, f'Удален из избранного: {calculation.name}')
    return redirect('history')

@login_required
def delete_calculation_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    log_action(request, 'DELETE_CALCULATION', 'Calculation', calc_id, f'Удален расчет {calculation.name}')
    calculation.delete()
    messages.success(request, 'Расчет удален')
    return redirect('history')

def safe_float(value):
    if value is None:
        return 0.0
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0

@login_required
def export_pdf_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    result = calculation.result
    
    log_action(request, 'EXPORT_PDF', 'Calculation', calc_id, f'Экспорт в PDF: {calculation.name}')
    
    font_path = r"C:\Windows\Fonts\arial.ttf"
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('Arial', font_path))
        font_name = 'Arial'
    else:
        font_name = 'Helvetica'
    
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    p.setFont(font_name, 16)
    p.drawString(100, height - 50, f"Результаты расчета: {calculation.name}")
    
    p.setFont(font_name, 12)
    p.drawString(100, height - 80, f"Дата: {calculation.created_at.strftime('%d.%m.%Y %H:%M')}")
    p.drawString(100, height - 100, f"Период: {calculation.get_period_display()}")
    p.drawString(100, height - 120, f"Доходы: {safe_float(calculation.income):,.2f} руб.")
    p.drawString(100, height - 140, f"Расходы: {safe_float(calculation.expenses):,.2f} руб.")
    
    p.drawString(100, height - 180, "Результаты:")
    p.drawString(100, height - 200, f"УСН 6%: {safe_float(result.usn_6):,.2f} руб. (нагрузка {safe_float(result.tax_burden_usn6):,.2f}%)")
    p.drawString(100, height - 220, f"УСН 15%: {safe_float(result.usn_15):,.2f} руб. (нагрузка {safe_float(result.tax_burden_usn15):,.2f}%)")
    p.drawString(100, height - 240, f"ОСН: {safe_float(result.osn_total):,.2f} руб. (нагрузка {safe_float(result.tax_burden_osn):,.2f}%)")
    
    p.drawString(100, height - 270, "Детали ОСН:")
    p.drawString(100, height - 290, f"  НДС: {safe_float(result.osn_nds):,.2f} руб.")
    p.drawString(100, height - 310, f"  Налог на прибыль: {safe_float(result.osn_profit):,.2f} руб.")
    
    if result.recommended == 'usn6':
        rec = "УСН 6%"
    elif result.recommended == 'usn15':
        rec = "УСН 15%"
    else:
        rec = "ОСН"
    
    p.setFont(font_name, 12)
    p.drawString(100, height - 350, f"Рекомендуемый режим: {rec}")
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="calc_{calc_id}.pdf"'
    return response

@login_required
def export_excel_view(request, calc_id):
    calculation = get_object_or_404(Calculation, id=calc_id, user=request.user)
    result = calculation.result
    
    log_action(request, 'EXPORT_EXCEL', 'Calculation', calc_id, f'Экспорт в Excel: {calculation.name}')
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Результаты расчета"
    
    ws['A1'] = 'Название расчета'
    ws['B1'] = str(calculation.name) if calculation.name else ''
    ws['A2'] = 'Дата'
    ws['B2'] = calculation.created_at.strftime('%d.%m.%Y %H:%M')
    ws['A3'] = 'Период'
    ws['B3'] = calculation.get_period_display()
    ws['A4'] = 'Доходы'
    ws['B4'] = safe_float(calculation.income)
    ws['A5'] = 'Расходы'
    ws['B5'] = safe_float(calculation.expenses)
    
    ws['A7'] = 'Режим'
    ws['B7'] = 'Сумма налога'
    ws['C7'] = 'Налоговая нагрузка (%)'
    
    ws['A8'] = 'УСН 6%'
    ws['B8'] = safe_float(result.usn_6)
    ws['C8'] = safe_float(result.tax_burden_usn6)
    
    ws['A9'] = 'УСН 15%'
    ws['B9'] = safe_float(result.usn_15)
    ws['C9'] = safe_float(result.tax_burden_usn15)
    
    ws['A10'] = 'ОСН'
    ws['B10'] = safe_float(result.osn_total)
    ws['C10'] = safe_float(result.tax_burden_osn)
    
    ws['A12'] = 'Детали ОСН:'
    ws['A13'] = 'НДС'
    ws['B13'] = safe_float(result.osn_nds)
    ws['A14'] = 'Налог на прибыль'
    ws['B14'] = safe_float(result.osn_profit)
    
    if result.recommended == 'usn6':
        rec = 'УСН 6%'
    elif result.recommended == 'usn15':
        rec = 'УСН 15%'
    else:
        rec = 'ОСН'
    ws['A16'] = 'Рекомендуемый режим'
    ws['B16'] = rec
    
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="calc_{calc_id}.xlsx"'
    wb.save(response)
    return response

def is_admin(user):
    return user.is_superuser

@login_required
def admin_panel_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    return render(request, 'calculator/admin_panel.html')

@login_required
def manage_users_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'calculator/manage_users.html', {'users': users})

@login_required
def create_user_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        is_admin_user = request.POST.get('is_admin') == 'on'
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь с таким именем уже существует')
            return redirect('create_user')
        
        if password != password2:
            messages.error(request, 'Пароли не совпадают')
            return redirect('create_user')
        
        if len(password) < 6:
            messages.error(request, 'Пароль должен содержать минимум 6 символов')
            return redirect('create_user')
        
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name
        )
        
        if is_admin_user:
            user.is_superuser = True
            user.is_staff = True
            user.save()
        
        log_action(request, 'CREATE_USER', 'User', user.id, f'Создан пользователь {username} (админ: {is_admin_user})')
        messages.success(request, f'Пользователь {username} успешно создан')
        return redirect('manage_users')
    
    return render(request, 'calculator/create_user.html')

@login_required
def edit_user_view(request, user_id):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    edit_user = get_object_or_404(User, id=user_id)
    
    if edit_user.is_superuser and edit_user.id == request.user.id:
        messages.error(request, 'Нельзя редактировать самого себя')
        return redirect('manage_users')
    
    if request.method == 'POST':
        edit_user.first_name = request.POST.get('first_name', '')
        edit_user.last_name = request.POST.get('last_name', '')
        edit_user.email = request.POST.get('email', '')
        
        is_admin_user = request.POST.get('is_admin') == 'on'
        
        if is_admin_user and not edit_user.is_superuser:
            edit_user.is_superuser = True
            edit_user.is_staff = True
        elif not is_admin_user and edit_user.is_superuser:
            edit_user.is_superuser = False
            edit_user.is_staff = False
        
        edit_user.save()
        
        password = request.POST.get('password')
        if password:
            if len(password) >= 6:
                edit_user.set_password(password)
                edit_user.save()
                messages.success(request, f'Пароль пользователя {edit_user.username} изменен')
            else:
                messages.error(request, 'Пароль должен быть не менее 6 символов')
        
        log_action(request, 'EDIT_USER', 'User', user_id, f'Отредактирован пользователь {edit_user.username}')
        messages.success(request, f'Пользователь {edit_user.username} обновлен')
        return redirect('manage_users')
    
    return render(request, 'calculator/edit_user.html', {'edit_user': edit_user})

@login_required
def delete_user_view(request, user_id):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    user_to_delete = get_object_or_404(User, id=user_id)
    
    if user_to_delete.is_superuser:
        messages.error(request, 'Нельзя удалить администратора')
    elif user_to_delete.id == request.user.id:
        messages.error(request, 'Нельзя удалить самого себя')
    else:
        log_action(request, 'DELETE_USER', 'User', user_id, f'Удален пользователь {user_to_delete.username}')
        user_to_delete.delete()
        messages.success(request, 'Пользователь удален')
    
    return redirect('manage_users')

@login_required
def system_settings_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    if request.method == 'POST':
        form = SystemSettingsForm(request.POST)
        if form.is_valid():
            SystemSetting.objects.update_or_create(setting_key='USN_6_RATE', defaults={'setting_value': str(form.cleaned_data['usn_6_rate'])})
            SystemSetting.objects.update_or_create(setting_key='USN_15_RATE', defaults={'setting_value': str(form.cleaned_data['usn_15_rate'])})
            SystemSetting.objects.update_or_create(setting_key='VAT_RATE', defaults={'setting_value': str(form.cleaned_data['vat_rate'])})
            SystemSetting.objects.update_or_create(setting_key='PROFIT_TAX_RATE', defaults={'setting_value': str(form.cleaned_data['profit_tax_rate'])})
            SystemSetting.objects.update_or_create(setting_key='USN_LIMIT_INCOME', defaults={'setting_value': str(form.cleaned_data['usn_limit_income'])})
            log_action(request, 'UPDATE_SETTINGS', 'System', None, 'Обновлены настройки системы')
            messages.success(request, 'Настройки сохранены')
            return redirect('system_settings')
    else:
        settings_data = {}
        for key in ['USN_6_RATE', 'USN_15_RATE', 'VAT_RATE', 'PROFIT_TAX_RATE', 'USN_LIMIT_INCOME']:
            setting = SystemSetting.objects.filter(setting_key=key).first()
            settings_data[key] = float(setting.setting_value) if setting else 0
        
        form = SystemSettingsForm(initial={
            'usn_6_rate': settings_data.get('USN_6_RATE', 6.00),
            'usn_15_rate': settings_data.get('USN_15_RATE', 15.00),
            'vat_rate': settings_data.get('VAT_RATE', 20.00),
            'profit_tax_rate': settings_data.get('PROFIT_TAX_RATE', 20.00),
            'usn_limit_income': settings_data.get('USN_LIMIT_INCOME', 200000000),
        })
    
    return render(request, 'calculator/system_settings.html', {'form': form})

@login_required
def audit_logs_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Доступ запрещен')
        return redirect('calculator')
    
    logs = AuditLog.objects.all().order_by('-created_at')[:100]
    return render(request, 'calculator/audit_logs.html', {'logs': logs})