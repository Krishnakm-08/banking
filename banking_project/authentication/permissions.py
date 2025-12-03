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
    Allow access only to users whose UserProfile.role == 'user'
    """
    def has_permission(self, request, view):
        # Ensure user is authenticated
        if not request.user or request.user.is_anonymous:
            return False
        
        # Check user profile exists
        if not hasattr(request.user, "userprofile"):
            return False
        
        # Check role
        return request.user.userprofile.role == "user"
