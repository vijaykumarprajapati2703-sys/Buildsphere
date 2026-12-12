from mainapp.models import UserInfo


def user_profile(request):
    """Makes the logged-in homeowner/contractor's name and profile picture
    available in every template (used for the header avatar so it shows the
    real uploaded photo instead of a hardcoded placeholder on every page,
    not just the profile page)."""
    data = {}
    try:
        if request.session.get('contractorid'):
            u = UserInfo.objects.filter(email=request.session['contractorid']).first()
            if u:
                data['profile_picture'] = u.picture.url if u.picture else None
        elif request.session.get('homeownerid'):
            u = UserInfo.objects.filter(email=request.session['homeownerid']).first()
            if u:
                data['profile_picture'] = u.picture.url if u.picture else None
    except Exception:
        pass
    return data
