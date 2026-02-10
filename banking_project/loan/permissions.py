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
    Subadmin must satisfy ALL:
    - role = 'subadmin'
    - is_staff = True
    - is_active = True
    - is_superuser = False
    """
    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        profile = getattr(user, "userprofile", None)

        return (
            profile and profile.role == "subadmin" and
            user.is_staff and
            not user.is_superuser and
            user.is_active
        )
    
class IsAdminOrSubAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user

        if not user.is_authenticated:
            return False

        # REAL SUPERUSER ALWAYS ALLOWED — no profile needed
        if user.is_superuser:
            return True

        profile = getattr(user, "userprofile", None)

        # If profile missing → block ONLY non-admins
        if not profile:
            return False

        # Django staff admins
        if profile.role == "admin" or user.is_staff:
            return True

        # Subadmin rules
        if (
            profile.role == "subadmin" and
            user.is_active and
            user.is_staff and
            profile.subadmin_approval_status == "approved"
        ):
            return True

        return False
