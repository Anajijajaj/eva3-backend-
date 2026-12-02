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

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def listar_usuarios(request):
    from django.contrib.auth.models import User, Group
    from clinica.models import Veterinario, Tutor
    from clinica.rbac import get_user_role

    if get_user_role(request.user) != "Admin":
        return Response({"detail": "Solo el Administrador puede gestionar usuarios."}, status=403)

    if request.method == "GET":
        data = []
        for u in User.objects.all().order_by("id"):
            vet = Veterinario.objects.filter(user=u).first()
            data.append({
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "rol": get_user_role(u),
                "is_active": u.is_active,
                "especialidad": vet.especialidad if vet else "",
            })
        return Response(data)

    # POST: Crear nuevo usuario con Argon2
    username = (request.data.get("username") or "").strip()
    password = (request.data.get("password") or "").strip()
    email = (request.data.get("email") or "").strip()
    first_name = (request.data.get("first_name") or "").strip()
    last_name = (request.data.get("last_name") or "").strip()
    rol = (request.data.get("rol") or "Usuario").strip()
    especialidad = (request.data.get("especialidad") or "Medicina Interna y Preventiva").strip()

    if not username or len(password) < 6:
        return Response({"detail": "Username y contraseña (mínimo 6 caracteres) son obligatorios."}, status=400)
    if User.objects.filter(username=username).exists():
        return Response({"detail": "El nombre de usuario ya existe."}, status=400)
    if rol not in ["Admin", "Doctor", "Usuario"]:
        return Response({"detail": "Rol inválido. Use Admin, Doctor o Usuario."}, status=400)

    u = User(username=username, email=email, first_name=first_name, last_name=last_name, is_active=True)
    u.set_password(password)
    u.save()
    grp, _ = Group.objects.get_or_create(name=rol)
    u.groups.set([grp])

    if rol == "Doctor":
        Veterinario.objects.update_or_create(user=u, defaults={"especialidad": especialidad})
    elif rol == "Usuario" and email:
        if not Tutor.objects.filter(email__iexact=email).exists():
            rut = (request.data.get("rut") or f"TEMP-{u.id}").strip()
            tel = (request.data.get("telefono") or "+56 9 0000 0000").strip()
            Tutor.objects.get_or_create(
                rut=rut,
                defaults={"nombre": first_name or username, "apellido": last_name or "Tutor", "telefono": tel, "email": email}
            )

    return Response({
        "id": u.id, "username": u.username, "email": u.email,
        "first_name": u.first_name, "last_name": u.last_name,
        "rol": rol, "is_active": u.is_active, "especialidad": especialidad if rol == "Doctor" else ""
    }, status=201)


@api_view(["GET", "PATCH", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def detalle_usuario(request, user_id):
    from django.contrib.auth.models import User, Group
    from clinica.models import Veterinario
    from clinica.rbac import get_user_role

    if get_user_role(request.user) != "Admin":
        return Response({"detail": "Solo el Administrador puede gestionar usuarios."}, status=403)

    u = User.objects.filter(id=user_id).first()
    if not u:
        return Response({"detail": "Usuario no encontrado."}, status=404)

    if request.method == "DELETE":
        if u.id == request.user.id:
            return Response({"detail": "No puedes desactivar tu propia cuenta de administrador."}, status=400)
        u.is_active = False
        u.save(update_fields=["is_active"])
        return Response({"detail": f"Cuenta '{u.username}' desactivada (soft-delete).", "id": u.id, "is_active": False})

    if request.method in ["PATCH", "PUT"]:
        if "is_active" in request.data:
            nuevo_estado = bool(request.data.get("is_active"))
            if not nuevo_estado and u.id == request.user.id:
                return Response({"detail": "No puedes desactivar tu propia cuenta."}, status=400)
            u.is_active = nuevo_estado
        for field in ["first_name", "last_name", "email"]:
            if field in request.data:
                setattr(u, field, (request.data.get(field) or "").strip())
        if request.data.get("password"):
            pwd = str(request.data.get("password")).strip()
            if len(pwd) >= 6:
                u.set_password(pwd)
        u.save()

        if "rol" in request.data and request.data["rol"] in ["Admin", "Doctor", "Usuario"]:
            grp, _ = Group.objects.get_or_create(name=request.data["rol"])
            u.groups.set([grp])
            if request.data["rol"] == "Doctor":
                esp = (request.data.get("especialidad") or "Medicina Interna y Preventiva").strip()
                Veterinario.objects.update_or_create(user=u, defaults={"especialidad": esp})
        elif "especialidad" in request.data and get_user_role(u) == "Doctor":
            Veterinario.objects.update_or_create(user=u, defaults={"especialidad": request.data["especialidad"].strip()})

    vet = Veterinario.objects.filter(user=u).first()
    return Response({
        "id": u.id, "username": u.username, "email": u.email,
        "first_name": u.first_name, "last_name": u.last_name,
        "rol": get_user_role(u), "is_active": u.is_active,
        "especialidad": vet.especialidad if vet else ""
    })
