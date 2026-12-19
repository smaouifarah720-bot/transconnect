from rest_framework import permissions


class IsChargeur(permissions.BasePermission):
    message = "Réservé aux chargeurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'c'
            and getattr(getattr(request.user, 'entreprise', None), 'type_entreprise', None) == 'c'
        )


class IsTransporteur(permissions.BasePermission):
    message = "Réservé aux transporteurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 't'
            and getattr(getattr(request.user, 'entreprise', None), 'type_entreprise', None) == 't'
        )


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    message = "Vous n'êtes pas propriétaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.role == 'admin':
            return True
        owner_field = getattr(view, 'owner_field', 'entreprise')
        obj_entreprise = getattr(obj, owner_field, None)
        user_entreprise = getattr(request.user, 'entreprise', None)
        return bool(obj_entreprise and user_entreprise and obj_entreprise == user_entreprise)
