import json
from datetime import datetime
from django.shortcuts import render, redirect
from django.views import View
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from .models import Record

class UploadView(View):
    def get(self, request):
        return render(request, 'importer/upload.html')

    def post(self, request):
        file = request.FILES.get('json_file')
        
        if not file:
            messages.error(request, "Файл не был загружен.")
            return redirect('upload')
        
        if not file.name.endswith('.json'):
            messages.error(request, "Пожалуйста, загрузите файл с расширением .json")
            return redirect('upload')

        try:
            content = file.read().decode('utf-8')
            data = json.loads(content)
        except json.JSONDecodeError:
            messages.error(request, "Ошибка: Файл не является валидным JSON.")
            return redirect('upload')
        except UnicodeDecodeError:
            messages.error(request, "Ошибка: Неверная кодировка файла. Используйте UTF-8.")
            return redirect('upload')

        if not isinstance(data, list):
            messages.error(request, "Ошибка: Корневой элемент JSON должен быть списком.")
            return redirect('upload')

        records_to_create = []
        
        try:
            with transaction.atomic():
                for idx, item in enumerate(data):
                    if not isinstance(item, dict):
                        raise ValueError(f"Элемент №{idx+1} не является JSON-объектом (словарем).")
                    
                    name = item.get('name')
                    date_str = item.get('date')
                    
                    if name is None:
                        raise ValueError(f"Элемент №{idx+1}: отсутствует ключ 'name'.")
                    if date_str is None:
                        raise ValueError(f"Элемент №{idx+1}: отсутствует ключ 'date'.")
                        
                    if not isinstance(name, str):
                        raise ValueError(f"Элемент №{idx+1}: 'name' должен быть строкой.")
                    if not isinstance(date_str, str):
                        raise ValueError(f"Элемент №{idx+1}: 'date' должен быть строкой.")
                        
                    if len(name) >= 50:
                        raise ValueError(f"Элемент №{idx+1}: длина 'name' превышает 49 символов (текущая длина: {len(name)}).")
                        
                    try:
                        # Parse date according to strict format
                        parsed_date = datetime.strptime(date_str, "%Y-%m-%d_%H:%M")
                    except ValueError:
                        raise ValueError(f"Элемент №{idx+1}: неверный формат 'date'. Ожидается YYYY-MM-DD_HH:mm.")
                        
                    records_to_create.append(Record(name=name, date=parsed_date))
                    
                # Bulk create records if everything is valid
                if records_to_create:
                    Record.objects.bulk_create(records_to_create)
                    
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('upload')
        except Exception as e:
            messages.error(request, f"Внутренняя ошибка при сохранении: {str(e)}")
            return redirect('upload')

        messages.success(request, f"Успешно загружено {len(records_to_create)} записей!")
        return redirect('records')


class RecordsView(TemplateView):
    template_name = 'importer/records.html'


class RecordsDataTablesAPIView(View):
    def get(self, request):
        # Parameters from DataTables
        draw = int(request.GET.get('draw', 1))
        start = int(request.GET.get('start', 0))
        length = int(request.GET.get('length', 10))
        search_value = request.GET.get('search[value]', '')
        order_column_idx = request.GET.get('order[0][column]')
        order_dir = request.GET.get('order[0][dir]', 'asc')
        
        # Columns mapped to model fields (index from DataTables -> model field)
        columns = ['name', 'date']
        
        queryset = Record.objects.all()
        records_total = queryset.count()
        
        # Filtering
        if search_value:
            queryset = queryset.filter(
                Q(name__icontains=search_value) | 
                Q(date__icontains=search_value)
            )
            
        records_filtered = queryset.count()
        
        # Sorting
        if order_column_idx is not None and int(order_column_idx) < len(columns):
            sort_column = columns[int(order_column_idx)]
            if order_dir == 'desc':
                sort_column = f"-{sort_column}"
            queryset = queryset.order_by(sort_column)
        else:
            queryset = queryset.order_by('-date') # Default ordering
            
        # Pagination
        if length != -1: # -1 means show all
            queryset = queryset[start:start+length]
            
        # Formatting data
        data = []
        for record in queryset:
            data.append([
                record.name,
                record.date.strftime("%Y-%m-%d %H:%M")
            ])
            
        return JsonResponse({
            "draw": draw,
            "recordsTotal": records_total,
            "recordsFiltered": records_filtered,
            "data": data
        })
