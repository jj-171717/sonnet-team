"""Pack sanitized handoff notes from stdin without removing mandatory checks."""
import argparse
import json
import sys


def encode(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':'))


def validate(data):
    if not isinstance(data,dict) or set(data)!={'goal','checks','risks','evidence'}:
        raise ValueError('Expected exactly goal, checks, risks and evidence')
    if not isinstance(data['goal'],str) or not data['goal'].strip() or not data['checks']:
        raise ValueError('Goal and acceptance checks required')
    for key in ('checks','risks','evidence'):
        items = data[key]
        if not isinstance(items,list) or any(not isinstance(v,str) or not v.strip() for v in items):
            raise ValueError('Expected lists of nonempty strings')


def compact(data,limit):
    validate(data)
    result = dict(data,evidence=[],omitted=[])
    seen = set()
    for index,item in enumerate(data['evidence'],1):
        if item in seen:
            continue
        seen.add(item)
        result['evidence'].append(item)
        if len(encode(result))>limit:
            result['evidence'].pop()
            omit(result,index,limit)
    return fit_metadata(result,data,limit)

def omit(result,index,limit):
    if 'omitted_count' in result:
        result['omitted_count'] += 1
        return
    result['omitted'].append(index)
    if len(encode(result))>limit and len(result['omitted'])>8:
        result['omitted_count'] = len(result.pop('omitted'))


def fit_metadata(result,data,limit):
    while result['evidence'] and len(encode(result))>limit:
        omit(result,data['evidence'].index(result['evidence'].pop())+1,limit)
    if len(encode(result))>limit:
        raise ValueError('Required content exceeds limit. Split the task.')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chars',type=int,default=1000)
    try:
        print(encode(compact(json.load(sys.stdin),parser.parse_args().chars)))
    except ValueError as error:
        parser.error(str(error))
