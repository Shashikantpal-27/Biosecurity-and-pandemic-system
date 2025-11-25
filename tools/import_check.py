import traceback
try:
    import src.services.api as api
    print('OK import, app type:', type(api.app))
except Exception as e:
    with open('import_error.txt','w',encoding='utf-8') as f:
        traceback.print_exc(file=f)
    print('FAILED; see import_error.txt')