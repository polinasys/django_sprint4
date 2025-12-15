from django.shortcuts import render, get_object_or_404, redirect
from django.http import Http404
from django.utils import timezone
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count

from .models import Post, Category, Comment
from .forms import PostForm, CommentForm, UserForm

User = get_user_model()
POSTS_PER_PAGE = 10


def get_page_obj(request, post_list):
    paginator = Paginator(post_list, POSTS_PER_PAGE) # Разбить на страницы по 10
    page_number = request.GET.get('page') # Получить номер страницы из URL
    return paginator.get_page(page_number) # Вернуть страницу


def index(request): # все опубликованные посты
    post_list = (
        Post.objects.select_related('category', 'location', 'author')
        .filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True
        )
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date') # Сортировка: сначала новые (минус = убывание)
    )

    page_obj = get_page_obj(request, post_list)

    context = {
        'page_obj': page_obj,
    }
    return render(request, 'blog/index.html', context)


def post_detail(request, post_id):
    post = get_object_or_404(
        Post.objects.select_related('category', 'location', 'author'),
        pk=post_id
    )

    # автор видит все, другие — только опубликованное
    if request.user != post.author:  # Если пользователь НЕ автор
        # Проверка можно ли показывать пост другим
        if (
            not post.is_published or  # Пост не опубликован
            not post.category.is_published or  # Категория не опубликована
            post.pub_date > timezone.now()  # Отложенная публикация
        ):
            raise Http404  # Скрываем от чужих
    # Если пользователь - автор — показываем все

    form = CommentForm()
    comments = post.comments.select_related('author')

    context = {
        'post': post,
        'form': form,
        'comments': comments
    }
    return render(request, 'blog/detail.html', context)


def category_posts(request, category_slug): # все посты определенной категории
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    post_list = (
        Post.objects.select_related('category', 'location', 'author')
        .filter(
            category=category,
            is_published=True,
            pub_date__lte=timezone.now(),
        )
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )

    page_obj = get_page_obj(request, post_list)

    context = {
        'category': category,
        'page_obj': page_obj,
    }
    return render(request, 'blog/category.html', context)


def profile_posts(request, username):
    """Показать посты пользователя."""
    # Находим автора по username
    author = get_object_or_404(User, username=username)

    # Берём ВСЕ посты автора (включая черновики и отложенные)
    post_list = (
        Post.objects.select_related('category', 'location', 'author')
        .filter(author=author)  # Все посты этого автора
        .annotate(comment_count=Count('comments'))  # Считаем комментарии
        .order_by('-pub_date')  # Сначала новые
    )

    # Фильтруем только если это чужой профиль
    if request.user != author:
        # Чужой пользователь видит ТОЛЬКО:
        post_list = post_list.filter(
            is_published=True,                # Опубликованные посты
            pub_date__lte=timezone.now(),     # Не отложенные (дата публикации <= сейчас)
            category__is_published=True,      # Категория тоже опубликована
        )
        # Теперь в post_list только посты, доступные для просмотра чужими
    
    # Если это свой профиль (request.user == author)
    # post_list остаётся ВСЕМИ постами (автор видит и черновики, и отложенные)

    page_obj = get_page_obj(request, post_list)

    context = {
        'profile': author,  # Объект пользователя
        'page_obj': page_obj,  # Посты с пагинацией
        'is_own_profile': request.user == author,  # Флаг: свой профиль или чужой
    }
    
    return render(request, 'blog/profile.html', context)


@login_required
def create_post(request):
    form = PostForm(request.POST or None, files=request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)

    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    
    # Только автор может редактировать
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    
    # Автор может редактировать любой свой пост 
    form = PostForm(
        request.POST or None,
        files=request.FILES or None,
        instance=post
    )
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)

    context = {'post': post}
    return render(request, 'blog/create.html', context)


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    form = CommentForm(request.POST or None)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.author = request.user
        comment.post = post
        comment.save()
    return redirect('blog:post_detail', id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', id=post_id)

    return render(
        request,
        'blog/comment.html',
        {'form': form, 'comment': comment}
    )


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        return redirect('blog:post_detail', id=post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', id=post_id)

    context = {'comment': comment}
    return render(request, 'blog/comment.html', context)


@login_required
def edit_profile(request):
    """Редактирование профиля пользователя."""
    form = UserForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        
        return redirect('blog:profile', username=request.user.username)
    
    return render(request, 'blog/user.html', {'form': form})
