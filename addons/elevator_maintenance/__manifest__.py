{
    "name": "Elevator Maintenance & Monitoring",
    "version": "18.0.1.0.0",
    "summary": "Monitor elevators through a REST API, auto-create maintenance "
               "requests on faults, and get AI-assisted fault diagnosis.",
    "category": "Services/Maintenance",
    "author": "Mohammed Khader",
    "license": "LGPL-3",
    "depends": ["base", "mail", "maintenance"],
    "data": [
        "security/ir.model.access.csv",
        "data/config_data.xml",
        "views/fault_log_views.xml",
        "views/elevator_views.xml",
        "views/maintenance_request_views.xml",
        "views/menus.xml",
    ],
    "installable": True,
    "application": True,
}
