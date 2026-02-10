from rest_framework.permissions import BasePermission

class IsAdmin(BasePermission):
    """
    Allows access to:
    - Django superusers
    - Django staff users
    - Users whose profile.role = 'admin'
    """
    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Allow Django superuser
        if user.is_superuser:
            return True

        # Allow Django staff (optional but recommended for admin)
        if user.is_staff:
            return True

        # Allow role-based admin
        profile = getattr(user, "userprofile", None)
        if profile and profile.role == "admin":
            return True

        return False
    
class IsUserRole(BasePermission):
    """
    Allow only authenticated users with profile.role == 'user' (not admin).
    If you want subadmins allowed later, update logic.
    """
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False

        # superusers / admins should not use user-only endpoints for applying
        if user.is_superuser:
            return False

        # check userprofile.role safely
        profile = getattr(user, "userprofile", None)
        if profile and profile.role == "user":
            return True

        return False


class IsSubAdmin(BasePermission):
    """
    Allows only:
    - Django staff users
    - AND userprofile.role == 'subadmin'
    """
    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Must be staff
        if not user.is_staff:
            return False

        # Must have role = subadmin
        profile = getattr(user, "userprofile", None)
        if profile and profile.role == "subadmin":
            return True

        return False

