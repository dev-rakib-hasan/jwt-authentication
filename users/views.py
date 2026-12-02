from jsonschema import ValidationError
from rest_framework import status
from .serializers import LoginResponseSerializer, ResetPasswordSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import(
    OTP,
    Blog,
    CustomUser,
    Like,
    Comment,
    
)
from django.contrib.auth.password_validation import validate_password
from drf_spectacular.utils import (
    extend_schema,
    OpenApiRequest,
    OpenApiResponse
)
from .utils import send_otp_email
from .serializers import(
    RegisterSerializer,
    LoginSerializer,
    BlogSerializer,
    LikeSerializer,
    CommentSerializer,
    OTPSerializer,
    
    
)
# Create your views here.
@extend_schema(
    tags=['Authentication'],
    summary="Register a new user.",
    request=RegisterSerializer,
    responses=RegisterSerializer,
)

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        return Response({
            'message':'Registration Successfull.',
            'user':serializer.data}, 
            status=status.HTTP_201_CREATED
        )
        
    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
    
@extend_schema(
    tags=['Authentication'],
    summary="Log in a user.",
    request=LoginSerializer,
    responses={
        200: LoginResponseSerializer,
        400: OpenApiResponse(description='Bad Request'),
        401: OpenApiResponse(description='Unauthorized')
    }
)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        user = authenticate(
            request,
            username=email,
            password=password
        )
        if user is not None:
         refresh = RefreshToken.for_user(user)

         return Response({
                'message': 'Login successful',
                'role': user.role,
                'username': user.username,
                'refresh': str(refresh),
                'access': str(refresh.access_token),
        })
         
        return Response({'eror':'Invalid Email Or Password'},status=status.HTTP_401_UNAUTHORIZED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#====================
# Blog Api
#====================

@extend_schema(
    tags=['Blog'],
    summary='create Blog',
    description=('Retrieve all blog or New blog'),
    request=BlogSerializer,
    responses={
        200:BlogSerializer(many=True),
        201:OpenApiResponse(description='Added Successfully,.'),
        400:OpenApiResponse(description='Validation Error')
    },
)

@api_view(['GET','POST'])
@permission_classes([AllowAny])
def blog_list_create(request):
    if request.method == 'GET':
        blogs = Blog.objects.all()
        serializer = BlogSerializer(blogs, many=True)
        return Response(serializer.data)
    
    if not request.user.is_authenticated:
        return Response(
            {'message':'Authentication Required'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    if request.user.role not in ['admin','author']:
        return Response(
            {'message':'Only Admin and Author can create blogs'},
            status=status.HTTP_403_FORBIDDEN
        )
        
    serializer = BlogSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save(user=request.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=['Blog'],
    summary='Retrieve update or delete blog',
    description='Retrieve Update or delete using ID.',
    request=BlogSerializer,
    responses={
        200:BlogSerializer,
        204:OpenApiResponse(description='Blog Deleted Successfully'),
        400:OpenApiResponse(description='Validation Error'),
        404:OpenApiResponse(description='Blog Not Found')
    },
)

@api_view(['GET','PUT','PATCH','DELETE'])
@permission_classes([AllowAny])
def blog_detail(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'GET':
        serializer = BlogSerializer(blog)
        return Response(serializer.data)
    # new code
    elif request.method in ['PUT','PATCH']:
        if request.user.role == 'admin':
            pass
        elif request.user.role == 'author' and blog.user == request.user:
            pass
        else:
            return Response(
                {'message':'You are not allowed to edit this blog'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if request.method == 'PATCH':
            serializer = BlogSerializer(
                blog,
                data=request.data,
                partial=True
                )
        else: 
            serializer = BlogSerializer(
                blog,
                data=request.data
                )
            
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    
    elif request.method == 'DELETE':

    # Admin: Delete any blog
      if request.user.role == 'admin':
        pass

    # Author: Delete own blog
      elif request.user.role == 'author' and blog.user == request.user:
        pass

      else:
        return Response(
            {'message': 'You are not allowed to delete this blog.'},
            status=status.HTTP_403_FORBIDDEN
        )

    blog.delete()

    return Response(
        {'message': 'Blog Deleted Successfully.'},
        status=status.HTTP_200_OK
    )
#===================
# Like Comment API
#===================

@extend_schema(
    tags=['Like'],
    summary='Like or Unlike Blog',
    request=LikeSerializer,
    responses={
        201:OpenApiResponse(description='Liked Succesfully.'),
        200:OpenApiResponse(description='Success.'),
        400:OpenApiResponse(description='Bad Request'),
        404:OpenApiResponse(description='Not Found.')
    }
)
@api_view(['POST','DELETE'])
@permission_classes([IsAuthenticated])
def blog_like(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'POST':
        like, created = Like.objects.get_or_create(
            user = request.user,
            blog = blog
        )
        if created:
            return Response(
                {'message': 'Liked Successfully.'},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {'message':'Already Liked.'},
            status=status.HTTP_200_OK
        )
    like = Like.objects.filter(
        user = request.user,
        blog = blog
    )
    if like.exists():
        like.delete()
        return Response(
            {'message':'Unliked Successfully.'},
            status=status.HTTP_200_OK
        )
    return Response(
        {'message':'you have not like this blog.'},
        status=status.HTTP_400_BAD_REQUEST
    )

@extend_schema(
    tags=['Comment'],
    summary='Retrieve, Create or Delete Blog Comments',
    request=CommentSerializer,
    responses={
        200: OpenApiResponse(description='Success'),
        201: CommentSerializer,
        400: OpenApiResponse(description='Validation Error'),
        401: OpenApiResponse(description='Authentication Required'),
        404: OpenApiResponse(description='Comment or Blog Not Found')
    }
) 
    
@api_view(['GET','POST','PATCH','DELETE'])
@permission_classes([AllowAny])
def blog_comment(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    
    if request.method == 'GET':
        comments = Comment.objects.filter(blog=blog)
        serializer = CommentSerializer(
            comments,
            many=True
        )
        return Response(serializer.data)
    if not request.user.is_authenticated:
        return Response(
            {'message':'Authentication Required'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    elif request.method == 'POST':
        serializer = CommentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, blog=blog)
    
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )
    elif request.method == 'PATCH':
        comment = get_object_or_404(
        Comment,
        id=pk,  
        blog=blog,
        user=request.user
)
        serializer = CommentSerializer(
            comment,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )
        
    
    
    
    elif request.method == 'DELETE':

        # Admin: Delete anyone's comment
        if request.user.role == 'admin':
            comments = get_object_or_404(
                Comment,
                id=request.data.get('comment_id'),
                blog=blog
            )

        # Author: Delete comments on own blog
        elif request.user.role == 'author' and blog.user == request.user:
            comments = get_object_or_404(
                Comment,
                id=request.data.get('comment_id'),
                blog=blog
            )

        # Normal User: Delete own comment only
        else:
            comments = get_object_or_404(
                Comment,
                id=request.data.get('comment_id'),
                blog=blog,
                user=request.user
            )

        comments.delete()

        return Response(
            {'message': 'Comment Deleted Successfully.'},
            status=status.HTTP_200_OK
        )


@extend_schema(
    tags=['Password Reset'],
    request=OTPSerializer,
    responses={200: {'description': 'OTP sent successfully.'}, 400: {'description': 'Invalid data.'}, 404: {'description': 'User not found.'}}
)
@api_view(['POST'])
@permission_classes([AllowAny])
def send_otp(request):

    serializer = OTPSerializer(data=request.data)

    if serializer.is_valid():

        email = serializer.validated_data['email']

        user = CustomUser.objects.filter(email=email).first()

        if user is None:
            return Response(
                {'message': 'User not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            send_otp_email(user)

        except Exception:
            return Response(
                {'message': 'Failed to send OTP email.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response(
            {'message': 'OTP sent successfully. Please check your email.'},
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



@extend_schema(
    tags=['Password Reset'],
    request=ResetPasswordSerializer,
    responses={200: {'description': 'Password reset successfully.'}, 400: {'description': 'Invalid data or OTP.'}, 404: {'description': 'User not found.'}}
)
@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password(request):
    serializer = ResetPasswordSerializer(data=request.data)

    if serializer.is_valid():
        email = serializer.validated_data['email']
        otp_code = serializer.validated_data['otp_code']
        new_password = serializer.validated_data['new_password']

        user = CustomUser.objects.filter(email=email).first()

        if user is None:
            return Response(
                {'message': 'Invalid email or OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp = OTP.objects.filter(
            user=user,
            is_used=False
        ).order_by('-created_at').first()

        if otp is None:
            return Response(
                {'message': 'OTP not found or already used.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if otp.attempts >= 5:
            otp.is_used = True
            otp.save()

            return Response(
                {'message': 'Maximum OTP attempts exceeded.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if otp.is_expired():
            otp.is_used = True
            otp.save()

            return Response(
                {'message': 'OTP has expired. Please request a new OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if otp.otp_code != otp_code:
            otp.attempts += 1

            if otp.attempts >= 5:
                otp.is_used = True

            otp.save()

            return Response(
                {'message': 'Invalid OTP.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Password validation
        try:
            validate_password(new_password, user)
        except ValidationError as error:
            return Response(
                {'message': error.messages},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Set new password
        user.set_password(new_password)
        user.save()

        # Mark OTP as used
        otp.is_used = True
        otp.save()

        return Response(
            {'message': 'Password reset successfully.'},
            status=status.HTTP_200_OK
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )
# refresh token view    
@extend_schema(
    tags=['Authentication'],
    summary='Refresh Access Token',
    description='Generate a new access token using a refresh token.'
)

@extend_schema(tags=['Authentication'])
class RefreshTokenView(TokenRefreshView):
    pass