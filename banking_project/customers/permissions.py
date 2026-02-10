
# from rest_framework.permissions import BasePermission

# class IsAdminUserCustom(BasePermission):
#     def has_permission(self, request, view):
#         user = request.user
        
#         if not user.is_authenticated:
#             return False
        
#         if user.is_superuser:
#             return True
        
#         profile = getattr(user, "userprofile", None)
#         return profile and profile.role == "admin"
