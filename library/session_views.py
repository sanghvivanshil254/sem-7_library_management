# Session and Cookie Views for Library Management System
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json

@login_required
def user_preferences(request):
    """
    Handle user preferences using sessions and cookies
    """
    if request.method == 'POST':
        # Store preferences in session
        request.session['theme'] = request.POST.get('theme', 'light')
        request.session['books_per_page'] = int(request.POST.get('books_per_page', 10))
        request.session['default_view'] = request.POST.get('default_view', 'grid')
        
        # Store last visited timestamp
        request.session['last_preferences_update'] = timezone.now().isoformat()
        
        # Create response with cookie
        response = JsonResponse({'status': 'success', 'message': 'Preferences saved'})
        
        # Set cookies that expire in 30 days
        response.set_cookie('user_theme', request.POST.get('theme', 'light'), max_age=30*24*60*60)
        response.set_cookie('preferred_language', request.POST.get('language', 'en'), max_age=30*24*60*60)
        
        return response
    
    # Get preferences from session and cookies
    context = {
        'theme': request.session.get('theme', request.COOKIES.get('user_theme', 'light')),
        'books_per_page': request.session.get('books_per_page', 10),
        'default_view': request.session.get('default_view', 'grid'),
        'preferred_language': request.COOKIES.get('preferred_language', 'en'),
        'last_update': request.session.get('last_preferences_update', 'Never'),
        'session_key': request.session.session_key,
        'visit_count': request.session.get('visit_count', 0),
    }
    
    return render(request, 'library/user_preferences.html', context)

@login_required 
def track_user_activity(request):
    """
    Track user activity using sessions
    """
    # Increment visit counter
    visit_count = request.session.get('visit_count', 0)
    request.session['visit_count'] = visit_count + 1
    
    # Track last pages visited (keep last 10)
    visited_pages = request.session.get('visited_pages', [])
    current_page = request.META.get('HTTP_REFERER', 'Unknown')
    
    if current_page not in visited_pages:
        visited_pages.append(current_page)
        if len(visited_pages) > 10:
            visited_pages = visited_pages[-10:]
    
    request.session['visited_pages'] = visited_pages
    request.session['last_activity'] = timezone.now().isoformat()
    
    # Store in cookie as well
    response = JsonResponse({
        'visit_count': request.session['visit_count'],
        'visited_pages': visited_pages,
        'session_info': {
            'session_key': request.session.session_key,
            'last_activity': request.session['last_activity']
        }
    })
    
    # Set activity cookie
    response.set_cookie('last_visit', timezone.now().isoformat(), max_age=24*60*60)
    
    return response

@login_required
def session_info(request):
    """
    Display session and cookie information
    """
    # Session data
    session_data = {
        'session_key': request.session.session_key,
        'visit_count': request.session.get('visit_count', 0),
        'theme': request.session.get('theme', 'Not set'),
        'books_per_page': request.session.get('books_per_page', 'Not set'),
        'last_activity': request.session.get('last_activity', 'Not set'),
        'visited_pages': request.session.get('visited_pages', []),
    }
    
    # Cookie data
    cookie_data = {
        'user_theme': request.COOKIES.get('user_theme', 'Not set'),
        'preferred_language': request.COOKIES.get('preferred_language', 'Not set'),
        'last_visit': request.COOKIES.get('last_visit', 'Not set'),
        'sessionid': request.COOKIES.get('sessionid', 'Not set'),
        'csrftoken': request.COOKIES.get('csrftoken', 'Not set'),
    }
    
    context = {
        'session_data': session_data,
        'cookie_data': cookie_data,
        'all_cookies': dict(request.COOKIES),
    }
    
    return render(request, 'library/session_info.html', context)

@csrf_exempt
def clear_session_data(request):
    """
    Clear session data (AJAX endpoint)
    """
    if request.method == 'POST':
        # Clear specific session data
        keys_to_clear = ['visit_count', 'visited_pages', 'theme', 'books_per_page', 'last_activity']
        for key in keys_to_clear:
            if key in request.session:
                del request.session[key]
        
        request.session.modified = True
        
        response = JsonResponse({'status': 'success', 'message': 'Session data cleared'})
        
        # Clear cookies
        response.delete_cookie('user_theme')
        response.delete_cookie('preferred_language')
        response.delete_cookie('last_visit')
        
        return response
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})

@login_required
def book_search_history(request):
    """
    Track book search history in session
    """
    search_query = request.GET.get('q', '')
    
    if search_query:
        # Track search history
        search_history = request.session.get('search_history', [])
        
        # Add new search (avoid duplicates)
        if search_query not in search_history:
            search_history.insert(0, search_query)
            
        # Keep only last 20 searches
        search_history = search_history[:20]
        request.session['search_history'] = search_history
    
    # Get search history for display
    search_history = request.session.get('search_history', [])
    
    context = {
        'search_history': search_history,
        'current_search': search_query,
    }
    
    return render(request, 'library/search_history.html', context)