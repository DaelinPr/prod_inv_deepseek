from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
import pandas as pd
from io import BytesIO
from app import db
from app.models import Room, Equipment

bp = Blueprint('main', __name__)


@bp.route('/')
def index():
    total_rooms = Room.query.count()
    total_equipment = Equipment.query.count()
    broken_equipment = Equipment.query.filter_by(status="В ремонте").count()
    return render_template('index.html',
                           total_rooms=total_rooms,
                           total_equipment=total_equipment,
                           broken_equipment=broken_equipment)


@bp.route('/rooms')
def room_list():
    # Фильтрация для кабинетов
    search_query = request.args.get('search', '')

    query = Room.query

    if search_query:
        query = query.filter(
            (Room.number.ilike(f'%{search_query}%')) |
            (Room.name.ilike(f'%{search_query}%')) |
            (Room.teacher.ilike(f'%{search_query}%'))
        )

    rooms = query.all()

    return render_template('rooms.html',
                           rooms=rooms,
                           current_search=search_query)


@bp.route('/room/<int:room_id>')
def room_detail(room_id):
    room = Room.query.get_or_404(room_id)
    return render_template('room_detail.html', room=room)


@bp.route('/add_room', methods=['GET', 'POST'])
def add_room():
    if request.method == 'POST':
        room_data = {
            'number': request.form['number'],
            'name': request.form['name'],
            'teacher': request.form['teacher']
        }
        new_room = Room(**room_data)
        db.session.add(new_room)
        db.session.commit()
        flash('Кабинет успешно добавлен!', 'success')
        return redirect(url_for('main.room_list'))
    return render_template('add_room.html')


@bp.route('/edit_room/<int:room_id>', methods=['GET', 'POST'])
def edit_room(room_id):
    room = Room.query.get_or_404(room_id)

    if request.method == 'POST':
        room.number = request.form['number']
        room.name = request.form['name']
        room.teacher = request.form['teacher']

        db.session.commit()
        flash('Данные кабинета обновлены!', 'success')
        return redirect(url_for('main.room_detail', room_id=room.id))

    return render_template('edit_room.html', room=room)


@bp.route('/delete_room/<int:room_id>', methods=['POST'])
def delete_room(room_id):
    room = Room.query.get_or_404(room_id)

    # Удаляем все оборудование в кабинете сначала
    Equipment.query.filter_by(room_id=room_id).delete()

    # Удаляем сам кабинет
    db.session.delete(room)
    db.session.commit()

    flash('Кабинет и всё его оборудование успешно удалены!', 'success')
    return redirect(url_for('main.room_list'))


@bp.route('/equipment')
def equipment_list():
    # Получаем параметры фильтрации из запроса
    room_filter = request.args.get('room', '')
    status_filter = request.args.get('status', '')
    search_query = request.args.get('search', '')

    # Базовый запрос
    query = Equipment.query

    # Применяем фильтры
    if room_filter:
        query = query.filter(Equipment.room_id == room_filter)
    if status_filter:
        query = query.filter(Equipment.status == status_filter)
    if search_query:
        query = query.filter(
            (Equipment.name.ilike(f'%{search_query}%')) |
            (Equipment.model.ilike(f'%{search_query}%')) |
            (Equipment.inventory_number.ilike(f'%{search_query}%')) |
            (Equipment.serial_number.ilike(f'%{search_query}%'))
        )

    equipments = query.all()
    rooms = Room.query.all()  # Для выпадающего списка кабинетов

    return render_template('equipment.html',
                           equipments=equipments,
                           rooms=rooms,
                           current_room_filter=room_filter,
                           current_status_filter=status_filter,
                           current_search=search_query)


@bp.route('/add_equipment', methods=['GET', 'POST'])
def add_equipment():
    if request.method == 'POST':
        equip_data = {
            'name': request.form['name'],
            'model': request.form['model'],
            'inventory_number': request.form['inventory_number'],
            'serial_number': request.form['serial_number'],
            'status': request.form['status'],
            'room_id': request.form['room_id']
        }
        new_equip = Equipment(**equip_data)
        db.session.add(new_equip)
        db.session.commit()
        flash('Оборудование успешно добавлено!', 'success')
        return redirect(url_for('main.equipment_list'))
    rooms = Room.query.all()
    return render_template('add_equipment.html', rooms=rooms)


@bp.route('/edit_equipment/<int:equipment_id>', methods=['GET', 'POST'])
def edit_equipment(equipment_id):
    equipment = Equipment.query.get_or_404(equipment_id)
    rooms = Room.query.all()

    if request.method == 'POST':
        equipment.name = request.form['name']
        equipment.model = request.form['model']
        equipment.inventory_number = request.form['inventory_number']
        equipment.serial_number = request.form['serial_number']
        equipment.status = request.form['status']
        equipment.room_id = request.form['room_id']

        db.session.commit()
        flash('Данные оборудования обновлены!', 'success')
        return redirect(url_for('main.room_detail', room_id=equipment.room_id))

    return render_template('edit_equipment.html', equipment=equipment, rooms=rooms)


@bp.route('/delete_equipment/<int:equipment_id>', methods=['POST'])
def delete_equipment(equipment_id):
    equipment = Equipment.query.get_or_404(equipment_id)
    room_id = equipment.room_id

    db.session.delete(equipment)
    db.session.commit()

    flash('Оборудование успешно удалено!', 'success')
    return redirect(url_for('main.room_detail', room_id=room_id))


@bp.route('/delete_equipment_from_list/<int:equipment_id>', methods=['POST'])
def delete_equipment_from_list(equipment_id):
    equipment = Equipment.query.get_or_404(equipment_id)

    db.session.delete(equipment)
    db.session.commit()

    flash('Оборудование успешно удалено!', 'success')
    return redirect(url_for('main.equipment_list'))


@bp.route('/export/equipment')
def export_equipment():
    # Получаем те же фильтры, что и для отображения
    room_filter = request.args.get('room', '')
    status_filter = request.args.get('status', '')
    search_query = request.args.get('search', '')

    query = Equipment.query

    if room_filter:
        query = query.filter(Equipment.room_id == room_filter)
    if status_filter:
        query = query.filter(Equipment.status == status_filter)
    if search_query:
        query = query.filter(
            (Equipment.name.ilike(f'%{search_query}%')) |
            (Equipment.model.ilike(f'%{search_query}%')) |
            (Equipment.inventory_number.ilike(f'%{search_query}%')) |
            (Equipment.serial_number.ilike(f'%{search_query}%'))
        )

    equipments = query.all()

    # Создаем DataFrame
    data = []
    for item in equipments:
        data.append({
            'Название': item.name,
            'Модель': item.model or '',
            'Инвентарный номер': item.inventory_number,
            'Серийный номер': item.serial_number or '',
            'Статус': item.status,
            'Кабинет': item.location.number if item.location else '',
            'Название кабинета': item.location.name if item.location else '',
            'Ответственный': item.location.teacher if item.location else '',
            'Дата приобретения': item.purchase_date.strftime('%d.%m.%Y') if item.purchase_date else ''
        })

    df = pd.DataFrame(data)

    # Создаем Excel файл в памяти
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Оборудование', index=False)

        # Настраиваем ширину колонок
        worksheet = writer.sheets['Оборудование']
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width

    output.seek(0)

    # Создаем имя файла с учетом фильтров
    filename = 'оборудование'
    if room_filter:
        room = Room.query.get(room_filter)
        if room:
            filename += f'_кабинет_{room.number}'
    if status_filter:
        filename += f'_{status_filter}'

    return send_file(output,
                     download_name=f'{filename}.xlsx',
                     as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


@bp.route('/export/rooms')
def export_rooms():
    search_query = request.args.get('search', '')

    query = Room.query

    if search_query:
        query = query.filter(
            (Room.number.ilike(f'%{search_query}%')) |
            (Room.name.ilike(f'%{search_query}%')) |
            (Room.teacher.ilike(f'%{search_query}%'))
        )

    rooms = query.all()

    # Создаем DataFrame с подробной информацией о кабинетах и оборудовании
    data = []
    for room in rooms:
        # Информация о кабинете
        room_data = {
            'Номер кабинета': room.number,
            'Название кабинета': room.name,
            'Ответственный': room.teacher or '',
            'Количество оборудования': len(room.equipment)
        }

        # Если в кабинете есть оборудование, добавляем его
        if room.equipment:
            for i, item in enumerate(room.equipment):
                if i > 0:
                    # Для последующего оборудования повторяем данные кабинета
                    room_data = {
                        'Номер кабинета': '',
                        'Название кабинета': '',
                        'Ответственный': '',
                        'Количество оборудования': ''
                    }

                equipment_data = {
                    'Оборудование': item.name,
                    'Модель': item.model or '',
                    'Инвентарный номер': item.inventory_number,
                    'Серийный номер': item.serial_number or '',
                    'Статус': item.status,
                    'Дата приобретения': item.purchase_date.strftime('%d.%m.%Y') if item.purchase_date else ''
                }

                data.append({**room_data, **equipment_data})
        else:
            # Если оборудования нет, добавляем только данные кабинета
            equipment_data = {
                'Оборудование': '',
                'Модель': '',
                'Инвентарный номер': '',
                'Серийный номер': '',
                'Статус': '',
                'Дата приобретения': ''
            }
            data.append({**room_data, **equipment_data})

    df = pd.DataFrame(data)

    # Создаем Excel файл в памяти
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Кабинеты', index=False)

        # Настраиваем ширину колонок
        worksheet = writer.sheets['Кабинеты']
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width

    output.seek(0)

    filename = 'кабинеты'
    if search_query:
        filename += f'_поиск_{search_query}'

    return send_file(output,
                     download_name=f'{filename}.xlsx',
                     as_attachment=True,
                     mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')