from rest_framework import permissions

class IsAdminOrSelf(permissions.BasePermission):
    """
    Custom permission to allow read access to either admin or the object owner (Self).
    Uses standard Django user flags for admin check.
    """

    def has_permission(self, request, view):
        # Allow POST (create) requests for any authenticated user
        if request.method == 'POST' and request.user.is_authenticated:
            return True
        
        # For GET (list/retrieve), check authentication
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Allow read access for superusers/admins
        # NOTE: This relies on the standard Django user admin flags (is_superuser/is_staff).
        # If your 'admin' role is defined only in your separate UserProfile model, 
        # you would need to access it here (e.g., if you created a custom property on the User model).
        if request.user.is_superuser or request.user.is_staff:
            return True

        # Allow read/write access if the user is the owner (Self)
        if obj.user == request.user:
            return True

        # Otherwise, deny access
        return False