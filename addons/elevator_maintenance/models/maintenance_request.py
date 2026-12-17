from odoo import fields, models


class MaintenanceRequest(models.Model):
    # Extends Odoo's existing maintenance.request model (classic inheritance).
    _inherit = "maintenance.request"

    elevator_id = fields.Many2one("elevator.elevator", string="Elevator", index=True)
    fault_log_ids = fields.One2many("elevator.fault.log", "request_id", string="Faults")
