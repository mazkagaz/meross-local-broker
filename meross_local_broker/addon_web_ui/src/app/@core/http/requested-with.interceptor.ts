import { Injectable } from '@angular/core';
import { HttpEvent, HttpHandler, HttpInterceptor, HttpRequest } from '@angular/common/http';
import { Observable } from 'rxjs';

/**
 * Marks every UI request as an explicit XHR. The broker rejects unsafe admin
 * requests without this header, which blocks cross-origin form CSRF.
 */
@Injectable({
  providedIn: 'root',
})
export class RequestedWithInterceptor implements HttpInterceptor {
  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    return next.handle(
      request.clone({
        setHeaders: { 'X-Requested-With': 'XMLHttpRequest' },
      })
    );
  }
}
