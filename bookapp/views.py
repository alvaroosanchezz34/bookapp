from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView, DeleteView, DetailView, TemplateView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Avg, Max, Min, Count

from bookapp.forms import BookForm
from bookapp.models import Book


class BookCreate(PermissionRequiredMixin, CreateView):
    permission_required = 'bookapp.add_book'
    model = Book
    form_class = BookForm
    template_name = 'bookapp/form.html'
    success_url = reverse_lazy('book_list')


class BookList(ListView):
    model = Book
    context_object_name = 'books'
    template_name = 'bookapp/list.html'
    paginate_by = 10

    VALID_ORDER_FIELDS = ['title', '-title', 'pages', '-pages', 'rating', '-rating',
                          'status', '-status', 'published_date', '-published_date']

    def get_queryset(self):
        qs = Book.objects.all()

        title_query = self.request.GET.get('q', '').strip()
        if title_query:
            qs = qs.filter(title__icontains=title_query)

        order_by = self.request.GET.get('order_by', 'title')
        if order_by not in self.VALID_ORDER_FIELDS:
            order_by = 'title'
        qs = qs.order_by(order_by)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['order_by'] = self.request.GET.get('order_by', 'title')
        params = self.request.GET.copy()
        params.pop('page', None)
        ctx['query_params'] = params.urlencode()
        return ctx


class BookUpdate(PermissionRequiredMixin, UpdateView):
    permission_required = 'bookapp.change_book'
    model = Book
    form_class = BookForm
    template_name = 'bookapp/form.html'
    success_url = reverse_lazy('book_list')


class BookDelete(PermissionRequiredMixin, DeleteView):
    permission_required = 'bookapp.delete_book'
    model = Book
    template_name = 'bookapp/confirm_delete.html'
    success_url = reverse_lazy('book_list')


class BookDetail(LoginRequiredMixin, DetailView):
    model = Book
    template_name = 'bookapp/detail.html'
    context_object_name = 'book'


class BookStats(TemplateView):
    template_name = 'bookapp/stats.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        books = Book.objects.all()

        ctx['book_max_pages'] = books.order_by('-pages').first()
        ctx['book_min_pages'] = books.order_by('pages').first()
        avg_pages = books.aggregate(avg=Avg('pages'))['avg']
        ctx['avg_pages'] = round(avg_pages, 1) if avg_pages else None
        avg_rating = books.aggregate(avg=Avg('rating'))['avg']
        ctx['avg_rating'] = round(avg_rating, 2) if avg_rating else None

        status_counts = books.values('status').annotate(count=Count('id'))
        status_map = dict(Book.STATUS_CHOICES)
        ctx['status_labels'] = [status_map.get(s['status'], s['status']) for s in status_counts]
        ctx['status_data'] = [s['count'] for s in status_counts]

        rating_counts = (
            books.exclude(rating__isnull=True)
            .values('rating')
            .annotate(count=Count('id'))
            .order_by('rating')
        )
        ctx['rating_labels'] = ['★' * r['rating'] for r in rating_counts]
        ctx['rating_data'] = [r['count'] for r in rating_counts]

        return ctx


def register(request):
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect('book_list')
    return render(request, 'bookapp/form.html', {'form': form})
