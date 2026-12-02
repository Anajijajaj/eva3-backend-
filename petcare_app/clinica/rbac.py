from rest_framework.permissions import BasePermission

RBAC_MATRIX = {
    "Admin": {
        "tutores":        ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "mascotas":       ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "veterinarios":   ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "citas":          ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "citasmedicas":   ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "fichas":         ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "fichasclinicas": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "recordatorios":  ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "usuarios":       ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        "especialidades": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    },
    "Doctor": {
        "tutores":        ["GET", "OPTIONS"],
        "mascotas":       ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "veterinarios":   ["GET", "OPTIONS"],
        "citas":          ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "citasmedicas":   ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "fichas":         ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "fichasclinicas": ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "recordatorios":  ["GET", "POST", "PUT", "PATCH", "OPTIONS"],
        "usuarios":       [],
        "especialidades": ["GET", "OPTIONS"],
    },
    "Usuario": {
        "tutores":        [],
        "mascotas":       ["GET", "POST", "OPTIONS"],
        "veterinarios":   ["GET", "OPTIONS"],
        "citas":          ["GET", "POST", "OPTIONS"],
        "citasmedicas":   ["GET", "POST", "OPTIONS"],
        "fichas":         [],
        "fichasclinicas": [],
        "recordatorios":  ["GET", "OPTIONS"],
        "usuarios":       [],
        "especialidades": ["GET", "OPTIONS"],
    },
}

def get_user_role(user):
    if not user or not user.is_authenticated:
        return "Anonimo"
    if user.is_superuser or user.groups.filter(name="Admin").exists():
        return "Admin"
    if user.groups.filter(name="Doctor").exists():
        return "Doctor"
    return "Usuario"

class PetCareRBACPermission(BasePermission):
    message = "Acceso denegado por política RBAC para tu rol."

    def has_permission(self, request, view):
        path = request.path.lower().strip("/")
        if path in ["", "api", "api/token", "api/token/refresh", "api/auth/registro"]:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        if path.startswith("api/auth/perfil") or path.startswith("api/auth/rbac"):
            return True
        role = get_user_role(request.user)
        if role == "Admin":
            return True
        parts = path.split("/")
        resource = parts[1] if len(parts) > 1 else ""
        if resource == "auth" and len(parts) > 2:
            resource = parts[2]
        allowed = RBAC_MATRIX.get(role, {}).get(resource, [])
        return request.method in allowed
