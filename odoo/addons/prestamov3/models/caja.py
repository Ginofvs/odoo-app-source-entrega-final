from odoo import models, fields, api
from odoo.exceptions import UserError

class Caja(models.Model):
    _name = 'mi_modulo.caja'
    _description = 'Modelo para gestionar las cajas'

    name = fields.Char(string="Nombre de la Caja", required=True)
    
    # Saldos iniciales
    saldo_inicial_efectivo = fields.Float(
        string="Saldo Inicial Efectivo", 
        default=0.0
    )
    saldo_inicial_transferencia = fields.Float(
        string="Saldo Inicial Transferencia", 
        default=0.0
    )

    # Suma de los saldos iniciales (solo lectura, se calcula en _compute_saldos_finales)
    saldo_inicial_total = fields.Float(
        string="Saldo Inicial Total",
        compute="_compute_saldos_finales",
        store=True
    )
    
    # Saldos finales (solo lectura)
    saldo_final_efectivo = fields.Float(
        string="Saldo Final Efectivo",
        compute="_compute_saldos_finales",
        store=True
    )
    saldo_final_transferencia = fields.Float(
        string="Saldo Final Transferencia",
        compute="_compute_saldos_finales",
        store=True
    )
    saldo_final_total = fields.Float(
        string="Saldo Final Total",
        compute="_compute_saldos_finales",
        store=True
    )
    
    # Tipo de caja (sin cambios)
    tipo_caja = fields.Selection([
        ('diaria', 'Caja Diaria'),
        ('mensual', 'Caja Mensual')
    ], string="Tipo de Caja", required=True, default='diaria')
    
    # Relación con movimientos de caja
    movimientos_ids = fields.One2many(
        'mi_modulo.movimientocaja', 
        'caja_id', 
        string="Movimientos"
    )

    # Campo para filtrar por fecha
    filter_fecha = fields.Date(
        string="Filtrar por Fecha"
    )

    # Movimientos filtrados
    filtered_movimientos_ids = fields.One2many(
        'mi_modulo.movimientocaja', 
        'caja_id',
        string="Movimientos Filtrados",
        compute="_compute_filtered_movimientos",
        store=False
    )

    @api.depends('filter_fecha', 'movimientos_ids')
    def _compute_filtered_movimientos(self):
        """Filtra los movimientos según la fecha seleccionada."""
        for caja in self:
            if caja.filter_fecha:
                caja.filtered_movimientos_ids = caja.movimientos_ids.filtered(
                    lambda m: m.fecha == caja.filter_fecha  # Eliminamos el .date() porque ya es un objeto 'date'
                )
            else:
                caja.filtered_movimientos_ids = caja.movimientos_ids

    @api.depends(
        'saldo_inicial_efectivo', 
        'saldo_inicial_transferencia',
        'movimientos_ids.tipo', 
        'movimientos_ids.monto'
    )
    def _compute_saldos_finales(self):
        """
        Cálculo de los saldos finales para efectivo y transferencias,
        más sus sumas totales.
        """
        for caja in self:
            # Saldos iniciales
            inicial_efectivo = caja.saldo_inicial_efectivo
            inicial_transfer = caja.saldo_inicial_transferencia
            
            # Se calculan los totales de ingresos y egresos por tipo
            ingresos_efectivo = sum(
                mov.monto for mov in caja.movimientos_ids 
                if mov.tipo == 'ingreso_efectivo'
            )
            egresos_efectivo = sum(
                mov.monto for mov in caja.movimientos_ids 
                if mov.tipo == 'egreso_efectivo'
            )
            ingresos_transfer = sum(
                mov.monto for mov in caja.movimientos_ids 
                if mov.tipo == 'ingreso_transferencia'
            )
            egresos_transfer = sum(
                mov.monto for mov in caja.movimientos_ids 
                if mov.tipo == 'egreso_transferencia'
            )
            
            # Saldos finales
            caja.saldo_final_efectivo = inicial_efectivo + ingresos_efectivo - egresos_efectivo
            caja.saldo_final_transferencia = inicial_transfer + ingresos_transfer - egresos_transfer
            
            # Totales
            caja.saldo_inicial_total = inicial_efectivo + inicial_transfer
            caja.saldo_final_total = caja.saldo_final_efectivo + caja.saldo_final_transferencia

    def action_cerrar_caja(self):
        """Método para cerrar la caja, registrando el cierre y sus movimientos."""
        self.ensure_one()  # Asegura que se esté trabajando con un solo registro
        hoy = fields.Date.today()  # Fecha de cierre (hoy)
        
        # Validamos que la caja no esté cerrada previamente
        if self.saldo_final_total <= 0:
            raise UserError("No se puede cerrar la caja si los saldos finales son cero o negativos.")
        
        # Crear un registro de "Caja Cerrada"
        caja_cerrada = self.env['mi_modulo.caja_cerrada'].create({
            'name': f"Cierre de Caja {self.name} - {hoy}",
            'fecha_cierre': hoy,
            'caja_id': self.id,
            'saldo_inicial_efectivo': self.saldo_inicial_efectivo,
            'saldo_inicial_transferencia': self.saldo_inicial_transferencia,
            'saldo_inicial_total': self.saldo_inicial_total,
            'saldo_final_efectivo': self.saldo_final_efectivo,
            'saldo_final_transferencia': self.saldo_final_transferencia,
            'saldo_final_total': self.saldo_final_total,
        })

        # Transferir los movimientos de la caja a la caja cerrada
        movimientos_hoy = self.movimientos_ids.filtered(lambda m: m.fecha == hoy)
        for mov in movimientos_hoy:
            self.env['mi_modulo.caja_cerrada_mov'].create({
                'caja_cerrada_id': caja_cerrada.id,
                'fecha': mov.fecha,
                'monto': mov.monto,
                'tipo': mov.tipo,
                'referencia': mov.referencia,
            })

        # Actualizar la caja para que el saldo inicial sea igual al saldo final
        self.write({
            'saldo_inicial_efectivo': self.saldo_final_efectivo,
            'saldo_inicial_transferencia': self.saldo_final_transferencia,
            'saldo_inicial_total': self.saldo_final_total,
        })

        self.movimientos_ids.unlink()

        # Opcional: Redirigir al formulario de la caja cerrada
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mi_modulo.caja_cerrada',
            'res_id': caja_cerrada.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_filtrar_hoy(self):
        """Aplicar filtro para mostrar solo los movimientos del día actual."""
        self.ensure_one()
        self.filter_fecha = fields.Date.today()

        # Buscar la vista en la base de datos
        view = self.env['ir.ui.view'].search(
            [('model', '=', 'mi_modulo.caja'), ('type', '=', 'form')], limit=1
        )

        if not view:
            raise ValueError("No se encontró una vista de formulario para 'mi_modulo.caja'.")

        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'res_model': 'mi_modulo.caja',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': view.id,
        }

    def action_limpiar_filtro(self):
        """Limpiar el filtro y mostrar todos los movimientos."""
        self.ensure_one()
        self.filter_fecha = False

        # Buscar la vista en la base de datos
        view = self.env['ir.ui.view'].search(
            [('model', '=', 'mi_modulo.caja'), ('type', '=', 'form')], limit=1
        )

        if not view:
            raise ValueError("No se encontró una vista de formulario para 'mi_modulo.caja'.")

        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'res_model': 'mi_modulo.caja',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': view.id,
        }
    

from odoo import models, fields, api

class MovimientoCaja(models.Model):
    _name = 'mi_modulo.movimientocaja'
    _description = 'Modelo para registrar los movimientos de caja'

    caja_id = fields.Many2one(
        'mi_modulo.caja', 
        string="Caja", 
        required=True, 
        ondelete="cascade"
    )
    fecha = fields.Date(
        string="Fecha del Movimiento", 
        default=fields.Date.today
    )

    periodo_mes = fields.Char(
    string="Mes del Movimiento",
    compute="_compute_periodo",
    store=True
    )

    periodo_anio = fields.Char(
    string="Año del Movimiento",
    compute="_compute_periodo",
    store=True
    )

    monto = fields.Float(string="Monto del Movimiento")
    referencia = fields.Char(string="Referencia")
    
    # Tipos de movimiento
    tipo = fields.Selection([
        ('ingreso_efectivo', 'Ingreso Efectivo'),
        ('egreso_efectivo', 'Egreso Efectivo'),
        ('ingreso_transferencia', 'Ingreso Transferencia'),
        ('egreso_transferencia', 'Egreso Transferencia'),
        # Transferencia de una caja a otra:
        ('transferencia_efectivo', 'Transferencia (Efectivo)'),
        ('transferencia_bancaria', 'Transferencia (Bancaria)'),
    ], string="Tipo de Movimiento", required=True)
    
    # Para indicar la caja destino en caso de que tipo sea transferencia
    caja_destino_id = fields.Many2one(
        'mi_modulo.caja', 
        string="Caja Destino",
        domain="[('id', '!=', caja_id)]",  # No puede transferir a la misma caja
        help="Selecciona la caja a la que se transferirá el dinero."
    )

    @api.depends("fecha")
    def _compute_periodo(self):
        for record in self:
            if record.fecha:
                record.periodo_mes = record.fecha.strftime("%m")  # Extrae el mes (ejemplo: "02" para febrero)
                record.periodo_anio = record.fecha.strftime("%Y")  # Extrae el año (ejemplo: "2024")
            else:
                record.periodo_mes = False
                record.periodo_anio = False
                
    @api.model
    def create(self, vals):
        """Realiza los cambios necesarios en las cajas al crear un movimiento."""
        movimiento = super().create(vals)

        # Si es una transferencia entre cajas, generamos el contramovimiento en la caja destino
        if movimiento.tipo in ('transferencia_efectivo', 'transferencia_bancaria'):
            if not movimiento.caja_destino_id:
                raise ValueError("Debe seleccionar una caja de destino para la transferencia.")

            # Determinar el tipo de ingreso correspondiente
            if movimiento.tipo == 'transferencia_efectivo':
                tipo_ingreso = 'ingreso_efectivo'
                referencia_destino = f"Transferencia en EFECTIVO recibida de {movimiento.caja_id.name}"
            else:
                tipo_ingreso = 'ingreso_transferencia'
                referencia_destino = f"Transferencia BANCARIA recibida de {movimiento.caja_id.name}"

            # Crear el movimiento de ingreso en la caja destino
            self.create({
                'caja_id': movimiento.caja_destino_id.id,
                'monto': movimiento.monto,
                'tipo': tipo_ingreso,
                'referencia': referencia_destino
            })

        return movimiento

class CajaCerrada(models.Model):
    _name = 'mi_modulo.caja_cerrada'
    _description = 'Registro de Caja Cerrada'

    name = fields.Char(
        string="Referencia de Cierre",
        help="Descripción o referencia para este cierre de caja."
    )
    fecha_cierre = fields.Date(
        string="Fecha de Cierre",
        required=True
    )
    caja_id = fields.Many2one(
        'mi_modulo.caja',
        string="Caja Original",
        ondelete='set null'
    )

    # Saldos iniciales en el momento de cerrar
    saldo_inicial_efectivo = fields.Float("Saldo Inicial Efectivo")
    saldo_inicial_transferencia = fields.Float("Saldo Inicial Transferencia")
    saldo_inicial_total = fields.Float("Saldo Inicial Total")

    # Saldos finales en el momento de cerrar
    saldo_final_efectivo = fields.Float("Saldo Final Efectivo")
    saldo_final_transferencia = fields.Float("Saldo Final Transferencia")
    saldo_final_total = fields.Float("Saldo Final Total")

    # Movimientos copiados en este cierre (relación con un submodelo de movimientos)
    movimiento_cerrado_ids = fields.One2many(
        'mi_modulo.caja_cerrada_mov',
        'caja_cerrada_id',
        string="Movimientos en Cierre"
    )

class CajaCerradaMovimiento(models.Model):
    _name = 'mi_modulo.caja_cerrada_mov'
    _description = 'Movimiento registrado en Caja Cerrada'

    caja_cerrada_id = fields.Many2one(
        'mi_modulo.caja_cerrada',
        string="Caja Cerrada",
        ondelete='cascade'
    )
    fecha = fields.Date("Fecha del Movimiento")
    monto = fields.Float("Monto")
    tipo = fields.Char("Tipo de Movimiento")
    referencia = fields.Char("Referencia")