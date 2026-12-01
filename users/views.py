from rest_framework import status
from .serializers import LoginResponseSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import(
    Blog,
    Like,
    Comment,
    
)
from drf_spectacular.utils import (
    extend_schema,
    OpenApiRequest,
    OpenApiResponse
)

from .serializers import(
    RegisterSerializer,
    LoginSerializer,
    BlogSerializer,
    LikeSerializer,
    CommentSerializer,
    
)
# Create your views here.
@extend_schema(
    tags=['Register'],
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
    tags=['Login'],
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


   

