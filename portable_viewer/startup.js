'use strict';
if (location.protocol === 'file:') {
  document.getElementById('fileNotice').classList.remove('hidden');
} else {
  document.getElementById('app').classList.remove('hidden');
}
