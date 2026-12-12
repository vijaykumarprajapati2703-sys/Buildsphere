function togglePass(){
  const p = document.getElementById('password');
  p.type = p.type === 'password' ? 'text' : 'password';
}
function togglePass(){
  const p = document.getElementById('password');
  const icon = document.getElementById('eyeIcon');

  if(p.type === 'password'){
    p.type = 'text';                    // password ab dikh raha hai
    icon.className = 'bi bi-eye';       // sirf eye icon
  } else {
    p.type = 'password';                // password wapas chhupa
    icon.className = 'bi bi-eye-slash'; // crossed eye icon
  }
}