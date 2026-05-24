from datetime import datetime
from itertools import permutations
from re import search

from django.contrib.admin.templatetags.admin_list import pagination
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.shortcuts import render,redirect
from django.template.defaultfilters import title

from .forms import BlogModelForms,CommentModelForm
from .models import BlogPost,Comment
from django.db import models


def index(request):
    blogs = BlogPost.objects.all()

    # Поиск
    search = request.GET.get("search")
    if search:
        blogs = blogs.filter(title__icontains=search)

    # Сортировка
    sort = request.GET.get("sort", "newest")  # по умолчанию новые сначала
    if sort == "oldest":
        blogs = blogs.order_by('date_published')
    else:  # newest или любое другое значение
        blogs = blogs.order_by('-date_published')

    paginator = Paginator(blogs, 5)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    title = "Главная страница"
    return render(request, 'blog/blog_list.html', {
        "page_obj": page_obj,
        "title": title,
        "search_query": search
    })

def contacts(request):
    users = User.objects.annotate(post_count=models.Count('blog_set')).order_by('-post_count')
    title = "Контакты"
    return render(request, 'blog/contacts.html', {"users": users, "title": title})

def detail(request, pk):
    try:
        blog = BlogPost.objects.get(pk=pk)
    except BlogPost.DoesNotExist:
        return render(request, 'blog/blog_detail.html', {"exception":"Такого блога не существует"})
    blogs = BlogPost.objects.all()

    title = blog.title

    count = str(request.GET.get("post"))
    comments = Comment.objects.filter(blog=blog).order_by("-date_published")


    if count == "prev":
        if blog.id == blogs.first().id:
            return redirect("blog:blog_detail",pk=blogs.last().id)
        prev_blog = blogs.filter(id__lt=blog.id).last()
        return redirect("blog:blog_detail", pk=prev_blog.id)


    if count == "next":
        if blog.id == blogs.last().id:
            return redirect("blog:blog_detail",pk=blogs.first().id)
        next_blog = blogs.filter(id__gt=blog.id).first()
        return redirect("blog:blog_detail", pk=next_blog.id)

    context = {
        "blog": blog,
        "title": title,
        "comments":comments
    }

    if request.method == "POST":
        form = CommentModelForm(request.POST)
        if form.is_valid():
            new_comment = form.save(commit=False)
            new_comment.author = request.user
            new_comment.date_published = datetime.now()
            new_comment.blog = blog
            new_comment.save()
            return redirect("blog:blog_detail", pk=pk)

    else:
        form = CommentModelForm()
    context["form"] = form
    return render(request, 'blog/blog_detail.html',context)

@permission_required("blog.add_blogpost")
@login_required
def create_blog(request):
    title ="Создание блога"
    action = "Создать"
    if request.method == "POST":
        form = BlogModelForms(request.POST, request.FILES)
        if form.is_valid():
            new_blog = form.save(commit=False)
            new_blog.author = request.user
            new_blog.date_published = datetime.now()
            new_blog.save()
            return redirect('blog:index')
    else:
        form = BlogModelForms()

    return render(request,'blog/create_update_blog.html',{"title": title, "form": form, "action": action})


def is_owner(func):
    def wrapper(request, *args, **kwargs):
        blog_id = kwargs.get("pk")
        if not blog_id:
            return redirect("blog:index")

        try:
            blog = BlogPost.objects.get(pk=blog_id)
            if blog.author == request.user or request.user.is_superuser:
                return func(request, *args, **kwargs)
        except BlogPost.DoesNotExist:
            pass

        return redirect("blog:index")

    return wrapper


@is_owner
@login_required
def update_blog(request, pk):
    try:
        blog = BlogPost.objects.get(pk=pk)
        title = f"Редактирование {blog.title}"
        action = "Изменить"

        if request.method == "POST":
            form = BlogModelForms(request.POST, request.FILES, instance=blog)
            if form.is_valid():
                form.save()
                return redirect("blog:blog_detail", pk=pk)
        else:
            form = BlogModelForms(instance=blog)

        return render(request, 'blog/create_update_blog.html', {
            "title": title,
            "form": form,
            "action": action
        })
    except BlogPost.DoesNotExist:
        return redirect("blog:index")


@is_owner
@login_required
def delete_blog(request, pk):
    try:
        blog = BlogPost.objects.get(pk=pk)
        blog.delete()
    except BlogPost.DoesNotExist:
        pass

    return redirect("blog:index")