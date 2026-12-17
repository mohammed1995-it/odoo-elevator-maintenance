from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Elevator(models.Model):
    _name = "elevator.elevator"
    _description = "Elevator"
    _inherit = ["mail.thread"]
    _order = "code"

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(
        string="Elevator Code",
        required=True,
        copy=False,
        help="Unique code the elevator's device sends to the API, e.g. E-001.",
    )
    partner_id = fields.Many2one("res.partner", string="Customer", tracking=True)
    location = fields.Char()
    floors = fields.Integer(default=5)
    current_floor = fields.Integer(readonly=True)
    state = fields.Selection(
        [("ok", "Working"), ("fault", "Fault"), ("offline", "Offline")],
        default="offline",
        required=True,
        tracking=True,
    )
    last_ping = fields.Datetime(string="Last Signal", readonly=True)
    fault_log_ids = fields.One2many("elevator.fault.log", "elevator_id", string="Fault Log")
    request_ids = fields.One2many("maintenance.request", "elevator_id", string="Maintenance Requests")
    open_request_count = fields.Integer(compute="_compute_open_request_count")

    _sql_constraints = [
        ("code_unique", "unique(code)", "The elevator code must be unique."),
    ]

    @api.depends("request_ids.stage_id.done")
    def _compute_open_request_count(self):
        for rec in self:
            rec.open_request_count = len(rec.request_ids.filtered(lambda r: not r.stage_id.done))

    @api.constrains("floors")
    def _check_floors(self):
        for rec in self:
            if rec.floors < 1:
                raise ValidationError("An elevator must serve at least 1 floor.")

    def action_view_requests(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Maintenance Requests",
            "res_model": "maintenance.request",
            "view_mode": "list,form",
            "domain": [("elevator_id", "=", self.id)],
            "context": {"default_elevator_id": self.id},
        }

    def _register_status(self, status, floor=None, fault_code=None, message=None):
        """Called by the API with the elevator's latest signal.

        Returns the fault log created for this signal (empty recordset if none).
        A repeated signal with the same fault code does not create a new log.
        """
        self.ensure_one()
        FaultLog = self.env["elevator.fault.log"]
        vals = {"last_ping": fields.Datetime.now()}
        if floor is not None:
            vals["current_floor"] = floor

        if status != "fault":
            vals["state"] = status
            self.write(vals)
            return FaultLog

        last_log = FaultLog.search([("elevator_id", "=", self.id)], limit=1)
        already_reported = self.state == "fault" and last_log.fault_code == fault_code
        vals["state"] = "fault"
        self.write(vals)
        if already_reported:
            return FaultLog

        log = FaultLog.create({
            "elevator_id": self.id,
            "fault_code": fault_code,
            "message": message,
        })
        log._create_maintenance_request()
        log._ai_diagnose()
        return log
