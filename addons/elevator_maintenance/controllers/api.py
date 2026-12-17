import hmac
import json

from odoo import http
from odoo.http import request

VALID_STATUSES = ("ok", "fault", "offline")


class ElevatorApi(http.Controller):

    def _authorized(self):
        expected = request.env["ir.config_parameter"].sudo().get_param("elevator.api_key")
        given = request.httprequest.headers.get("X-API-Key", "")
        return bool(expected) and hmac.compare_digest(given, expected)

    def _error(self, message, status):
        return request.make_json_response({"ok": False, "error": message}, status=status)

    def _find_elevator(self, code):
        return request.env["elevator.elevator"].sudo().search([("code", "=", code)], limit=1)

    @http.route("/api/elevator/status", type="http", auth="public",
                methods=["POST"], csrf=False)
    def post_status(self, **kwargs):
        """Receive a status signal from an elevator device.

        Body (JSON):
          {"elevator_code": "E-001", "status": "ok" | "fault" | "offline",
           "floor": 3, "fault_code": "E02", "message": "Motor overheating"}
        Header: X-API-Key: <value of system parameter elevator.api_key>
        """
        if not self._authorized():
            return self._error("unauthorized", 401)
        try:
            data = json.loads(request.httprequest.get_data() or b"{}")
        except ValueError:
            return self._error("body must be valid JSON", 400)
        if not isinstance(data, dict):
            return self._error("body must be a JSON object", 400)

        code = data.get("elevator_code")
        status = data.get("status")
        if not code or status not in VALID_STATUSES:
            return self._error("elevator_code and a valid status are required", 400)
        if status == "fault" and not data.get("fault_code"):
            return self._error("fault_code is required when status is fault", 400)

        floor = data.get("floor")
        if floor is not None:
            try:
                floor = int(floor)
            except (TypeError, ValueError):
                return self._error("floor must be an integer", 400)

        elevator = self._find_elevator(code)
        if not elevator:
            return self._error(f"unknown elevator {code}", 404)

        log = elevator._register_status(status, floor, data.get("fault_code"), data.get("message"))
        return request.make_json_response({
            "ok": True,
            "elevator": elevator.code,
            "state": elevator.state,
            "fault_log_id": log.id or None,
            "maintenance_request_id": log.request_id.id or None,
        })

    @http.route("/api/elevator/<string:code>", type="http", auth="public",
                methods=["GET"], csrf=False)
    def get_elevator(self, code, **kwargs):
        """Let other systems read an elevator's current state."""
        if not self._authorized():
            return self._error("unauthorized", 401)
        elevator = self._find_elevator(code)
        if not elevator:
            return self._error(f"unknown elevator {code}", 404)
        return request.make_json_response({
            "ok": True,
            "code": elevator.code,
            "name": elevator.name,
            "state": elevator.state,
            "current_floor": elevator.current_floor,
            "last_signal": elevator.last_ping and elevator.last_ping.isoformat(),
            "open_requests": elevator.open_request_count,
        })
