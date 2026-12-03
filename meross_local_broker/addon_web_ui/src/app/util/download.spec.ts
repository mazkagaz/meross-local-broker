import { fakeAsync, tick } from '@angular/core/testing';

import { BLOB_REVOKE_DELAY_MS, saveBlob } from './download';

describe('saveBlob', () => {
  it('keeps the blob URL alive for the Android WebView download listener', fakeAsync(() => {
    spyOn(URL, 'createObjectURL').and.returnValue('blob:capture');
    spyOn(URL, 'revokeObjectURL');
    spyOn(HTMLAnchorElement.prototype, 'click');
    const append = spyOn(document.body, 'appendChild').and.callThrough();
    const remove = spyOn(Element.prototype, 'remove').and.callThrough();

    saveBlob(new Blob(['zip']), 'capture.zip');

    expect(URL.createObjectURL).toHaveBeenCalled();
    expect(append).toHaveBeenCalled();
    expect(HTMLAnchorElement.prototype.click).toHaveBeenCalled();
    expect(remove).toHaveBeenCalled();
    expect(URL.revokeObjectURL).not.toHaveBeenCalled();

    tick(BLOB_REVOKE_DELAY_MS - 1);
    expect(URL.revokeObjectURL).not.toHaveBeenCalled();

    tick(1);
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:capture');
  }));
});
