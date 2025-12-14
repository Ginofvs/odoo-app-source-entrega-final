from odoo import http
from odoo.http import request
from io import BytesIO
import xlsxwriter

class LoanPaymentController(http.Controller):
    
    from odoo import http
from odoo.http import request

class LoanPaymentController(http.Controller):


    @http.route('/api/payment/daily/update', type='json', auth='public', methods=['POST'], csrf=False)
    def update_daily_payment(self, **post):
        try:
            # Recupera el ID y los nuevos valores enviados en la petición JSON
            payment_id = post.get('id')
            payment_met = post.get('payment_met')
            paid_amount = post.get('paid_amount')
            paid_amount_cash = post.get('paid_amount_cash')
            paid_amount_transferencia = post.get('paid_amount_transferencia')
            
            # Validación básica de parámetros
            if not payment_id:
                return {'error': 'Falta el id del pago.'}
            if not payment_met:
                return {'error': 'Debes especificar un método de pago para generar el registro.'}

            # Asegurarse de que los valores de `payment_met` sean correctos
            if payment_met not in ['cash', 'bbva', 'interbank', 'bcn', 'mixto', 'plin', 'yape']:
                return {'error': 'El método de pago especificado no es válido.'}

            # Busca el registro usando el modelo (nota: el nombre técnico del modelo debe ser el correcto, por ejemplo "loan.payment")
            payment = request.env['loan.payment'].sudo().browse(int(payment_id))
            if not payment.exists():
                return {'error': 'Registro no encontrado.'}

            # Si el método de pago es 'mixto'
            if payment_met == 'mixto':
                if not (paid_amount_cash and paid_amount_transferencia):
                    return {'error': 'Para pagos mixtos, debes especificar tanto el monto en efectivo como el monto por transferencia.'}
                if float(paid_amount_cash) <= 0 or float(paid_amount_transferencia) <= 0:
                    return {'error': 'Los montos pagados en efectivo y transferencia deben ser mayores a 0 para pagos mixtos.'}

                # Actualiza los campos de pago mixto
                payment.write({
                    'paid_amount_cash': float(paid_amount_cash),
                    'paid_amount_transferencia': float(paid_amount_transferencia),
                    'payment_met': payment_met,
                })
            else:
                # Si el pago no es mixto, actualizamos solo el campo 'paid_amount'
                if paid_amount is None or paid_amount < 0:
                    return {'error': 'El monto pagado debe ser mayor o igual a 0.'}

                # Actualiza solo el campo paid_amount
                payment.write({
                    'paid_amount': float(paid_amount),
                    'payment_met': payment_met,
                })
            
            return {'success': 'Pago diario actualizado correctamente.'}
        
        except Exception as e:
            return {'error': str(e)}


    
    @http.route('/api/payment/monthly/update', type='json', auth='public', methods=['POST'], csrf=False)
    def update_monthly_payment(self, **post):
        try:
            # Extraemos los parámetros de la petición
            payment_id = post.get('id')
            payment_met = post.get('payment_met')
            interest_paid = post.get('interest_paid')
            capital_paid = post.get('capital_paid')
            
            if not payment_id:
                return {'error': 'Falta el id del pago.'}
            
            # Buscamos el registro
            payment = request.env['loan.payment'].sudo().browse(int(payment_id))
            if not payment.exists():
                return {'error': 'Registro no encontrado.'}
            
            # Escribimos los campos actualizados en el registro
            payment.write({
                'payment_met': payment_met,
                'interest_paid': interest_paid,
                'capital_paid': capital_paid,
            })
            
            return {'success': 'Pago mensual actualizado correctamente.'}
        except Exception as e:
            return {'error': str(e)}
    
    @http.route('/api/roles/auth', type='json', auth='none', methods=['POST'], csrf=False)
    def custom_auth(self, **kwargs):
        """
        Endpoint personalizado que, dados los parámetros (db, login, password),
        autentica al usuario y devuelve su uid y rol (campo x_role) si las credenciales
        son correctas.
        """
        # Extraemos los parámetros de la petición JSON
        db = kwargs.get('db')
        login = kwargs.get('login')
        password = kwargs.get('password')
        
        # Validar que se hayan enviado todos los parámetros necesarios
        if not db or not login or not password:
            return {
                'error': 'Faltan uno o más parámetros requeridos: db, login, password.'
            }
        
        
        # Autenticamos al usuario usando el mecanismo nativo
        uid = request.session.authenticate(db, login, password)
        if not uid:
            return {
                'error': 'Credenciales inválidas.'
            }
        
        # Obtenemos el usuario y su rol (x_role)
        user = request.env['res.users'].sudo().browse(uid)
        role = user.x_role if user and user.x_role else ''
        
        # Devolvemos el resultado
        return {
            'uid': uid,
            'role': role
        }
    
    @http.route('/loan/payments/export', type='http', auth='user')
    def export_payments(self, payment_period):
        # Obtener los pagos dependiendo de si es diario o mensual
        if payment_period == 'daily':
            payments = request.env['loan.payment'].search([('payment_period', '=', 'daily')])
        else:
            payments = request.env['loan.payment'].search([('payment_period', '=', 'monthly')])
        
        # Crear el archivo Excel en memoria
        output = BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Pagos de Préstamo')
        
        # Definir los encabezados
        if payment_period == 'daily':
            headers = [
                'Número de Préstamo', 'Cliente (DNI/RUC)', 'Vendedor Asignado',
                'Fecha de Pago Programada', 'Fecha de Pago Real', 'Monto Esperado', 
                'Método de pago', 'Monto Pagado', 'Monto Pagado en Efectivo (Diario)', 
                'Monto Pagado por Transferencia (Diario)', 'Estado del Pago'
            ]
        else:
            headers = [
                'Número de Préstamo', 'Cliente (DNI/RUC)', 'Vendedor Asignado',
                'Fecha de Pago Programada', 'Fecha de Pago Real', 'Monto Esperado', 
                'Método de pago', 'Interés Pagado', 'Capital Pagado',
                'Interés Pagado en Efectivo (Mensual)', 'Interés Pagado por Transferencia (Mensual)', 
                'Capital Pagado en Efectivo (Mensual)', 'Capital Pagado por Transferencia (Mensual)',
                'Estado del Pago'
            ]
        
        # Aplicar formato para los títulos
        header_format = workbook.add_format({
            'bold': True,
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#D9EAD3',  # Color suave de fondo
            'font_size': 12,
            'text_wrap': True
        })

        # Escribir los encabezados en el archivo
        for col_num, header in enumerate(headers):
            worksheet.write(0, col_num, header, header_format)
        
        # Ajustar el ancho de las columnas
        for col_num in range(len(headers)):
            worksheet.set_column(col_num, col_num, 20)  # Establece el ancho de las columnas

        # Recorrer los pagos y escribir las filas
        row = 1
        for payment in payments:
            worksheet.write(row, 0, payment.loan_id.name)  # Número de préstamo
            worksheet.write(row, 1, payment.partner_id.name)  # Cliente
            worksheet.write(row, 2, payment.partner_salesperson.name if payment.partner_salesperson else "")  # Vendedor Asignado
            worksheet.write(row, 3, payment.payment_date.strftime('%Y-%m-%d') if payment.payment_date else "")  # Fecha de Pago Programada
            worksheet.write(row, 4, payment.actual_payment_date.strftime('%Y-%m-%d') if payment.actual_payment_date else "")  # Fecha de Pago Real
            worksheet.write(row, 5, round(payment.payment_amount, 2))  # Monto Esperado

            # Cambiar los valores de payment_met y payment_status
            payment_met = {
                'cash': 'Efectivo',
                'bbva': 'BBVA - Transferencia',
                'interbank': 'INTERBANK - Transferencia',
                'bcn': 'Banco de la Nación - Transferencia',
                'plin': 'Plin',
                'yape': 'Yape',
                'mixto': 'Mixto'
            }
            worksheet.write(row, 6, payment_met.get(payment.payment_met, ''))  # Método de pago

            worksheet.write(row, 7, round(payment.paid_amount, 2))  # Monto Pagado
            worksheet.write(row, 8, round(payment.paid_amount_cash, 2))  # Monto Pagado en Efectivo (Diario)
            worksheet.write(row, 9, round(payment.paid_amount_transferencia, 2))  # Monto Pagado por Transferencia (Diario)

            payment_status = {
                'pending': 'Pendiente',
                'partial': 'Parcial',
                'paid': 'Pagado',
                'overpaid': 'Excedido'
            }
            worksheet.write(row, 10, payment_status.get(payment.payment_status, ''))  # Estado del Pago

            # Si es mensual, agregar los valores relacionados con mensual
            if payment_period == 'monthly':
                worksheet.write(row, 8, round(payment.interest_paid, 2))  # Interés Pagado
                worksheet.write(row, 9, round(payment.capital_paid, 2))  # Capital Pagado
                worksheet.write(row, 10, round(payment.interest_paid_cash, 2))  # Interés Pagado en Efectivo (Mensual)
                worksheet.write(row, 11, round(payment.interest_paid_transferencia, 2))  # Interés Pagado por Transferencia (Mensual)
                worksheet.write(row, 12, round(payment.capital_paid_cash, 2))  # Capital Pagado en Efectivo (Mensual)
                worksheet.write(row, 13, round(payment.capital_paid_transferencia, 2))  # Capital Pagado por Transferencia (Mensual)

            row += 1

        # Cerrar el archivo Excel
        workbook.close()

        # Preparar la respuesta HTTP para la descarga
        output.seek(0)
        response = request.make_response(output.read(), headers=[
            ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
            ('Content-Disposition', 'attachment; filename="pagos.xlsx"')
        ])
        return response