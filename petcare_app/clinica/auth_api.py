from django.contrib.auth.models import User, Group
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .rbac import get_user_role, RBAC_MATRIX

@api_view(["POST"])
@permission_classes([AllowAny])
def registro_usuario(request):
    data = request.data
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    rol = data.get("rol") if data.get("rol") in ["Admin", "Doctor", "Usuario"] else "Usuario"
    if not username or not password:
        return Response({"error": "Usuario y contraseña obligatorios"}, status=400)
    if User.objects.filter(username=username).exists():
        return Response({"error": "Ese nombre de usuario ya existe"}, status=400)
    user = User.objects.create_user(
        username=username, password=password,
        email=data.get("email", ""),
        first_name=data.get("first_name", ""),
        last_name=data.get("last_name", ""),
    )
    user.is_staff = (rol == "Admin")
    user.is_superuser = (rol == "Admin")
    user.save()
    grp, _ = Group.objects.get_or_create(name=rol)
    user.groups.add(grp)
    return Response({
        "id": user.id, "username": user.username,
        "first_name": user.first_name, "last_name": user.last_name,
        "email": user.email, "rol": rol
    }, status=status.HTTP_201_CREATED)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def perfil_usuario(request):
    u = request.user
    role = get_user_role(u)
    return Response({
        "id": u.id, "username": u.username, "email": u.email,
        "first_name": u.first_name, "last_name": u.last_name,
        "rol": role, "permisos": RBAC_MATRIX.get(role, {})
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def rbac_info(request):
    return Response({"rol_actual": get_user_role(request.user), "matriz": RBAC_MATRIX})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def listar_usuarios(request):
    if get_user_role(request.user) != "Admin":
        return Response({"error": "Solo Admin"}, status=403)
    return Response([
        {
            "id": u.id, "username": u.username,
            "first_name": u.first_name, "last_name": u.last_name,
            "email": u.email, "rol": get_user_role(u)
        }
        for u in User.objects.all().order_by("id")
    ])

@api_view(["PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def detalle_usuario(request, user_id):
    if get_user_role(request.user) != "Admin":
        return Response({"error": "Solo Admin"}, status=403)
    try:
        target = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return Response({"error": "Usuario no encontrado"}, status=404)
    if request.method == "DELETE":
        if target.id != request.user.id:
            target.delete()
        return Response(status=204)
    data = request.data
    if data.get("username"):
        target.username = data["username"]
    if "first_name" in data:
        target.first_name = data["first_name"]
    if "last_name" in data:
        target.last_name = data["last_name"]
    if "email" in data:
        target.email = data["email"]
    if data.get("password"):
        target.set_password(data["password"])
    rol = data.get("rol")
    if rol in ["Admin", "Doctor", "Usuario"]:
        target.groups.clear()
        grp, _ = Group.objects.get_or_create(name=rol)
        target.groups.add(grp)
        target.is_staff = (rol == "Admin")
        target.is_superuser = (rol == "Admin")
    target.save()
    return Response({
        "id": target.id, "username": target.username,
        "first_name": target.first_name, "last_name": target.last_name,
        "email": target.email, "rol": get_user_role(target)
    })
