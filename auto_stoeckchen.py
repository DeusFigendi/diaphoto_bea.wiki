import subprocess
import re
from datetime import date
from datetime import timedelta
from urllib import request
import json

def diadate_to_date(s):
	this_year = int('20'+str(s)[0:2])
	this_week = int(str(s)[2:4])
	return_date = date(this_year-1,12,28) + timedelta(weeks=this_week)
	return(return_date + timedelta(days=2))
	
def date_to_diadate(d):
	this_year = str(d.isocalendar()[0])[2:4]
	if(int(this_year) < 10): this_year = '0'+this_year
	this_week = str(d.isocalendar()[1])
	if(int(this_week) < 10): this_week = '0'+this_week
	return(this_year+this_week)

def correct_col_width(r,w):
	# r should be a list of strings representing a table-row
	# w should be a list of integers telling how width every col should be
	for i in range(0,len(r)):
		if (len(r[i]) < w[i]):
			if(len(r[i]) > 0):
				if(r[i][0] != ' '):
					r[i] = ' '+r[i]
			while(len(r[i]) < w[i]):
				r[i] = r[i]+' '
	return(r)

# first of all pull the repo to get up to date…

foo = subprocess.run(['git','pull'])

# open Stöckchenliste and parse it

stoeckchenliste_file = open('Stöckenliste.md','r')


# split the text into pre-text, the table itself and kinda post-text
# so we need to identify the table…
# a table-row is ALWAYS 
#    \n|text|text|text|text|\n

parser_state = 0
pre_text = []
table_row = []
table_itself = []
post_text = []

for i in stoeckchenliste_file:
	if (parser_state == 0):
		# this means we are BEFORE the table
		if(re.fullmatch('(^|\n)(\|[^\|]+)+\|(\n|$)',i)):
			parser_state = 1
		else:
			pre_text.append(i)
	if (parser_state == 1):
		# this is spare…
		parser_state = 2
	if (parser_state == 2):
		# this means we are IN the table
		if(re.fullmatch('(^|\n)(\|[^\|]+)+\|\s*(\n|$)',i)):
			table_row = i.split('|')
			table_itself.append(table_row)
		else:
			parser_state = 3
	if (parser_state == 3):
		# this is spare…
		parser_state = 4
	if (parser_state == 4):
		# this means we are BEHIND the table
		post_text.append(i)

stoeckchenliste_file.close()

# remove all trailing "empty" lines
my_line_no = len(table_itself)-1
loop_the_loop = True

while loop_the_loop:
	if(bool(re.fullmatch('\s+',table_itself[my_line_no][2])) & bool(re.fullmatch('\s+',table_itself[my_line_no][3]))):
		table_itself.pop(my_line_no)
	else:
		loop_the_loop = False		
	my_line_no = my_line_no-1
	if (my_line_no < 0):
		loop_the_loop = False


my_line_no = len(table_itself)-1
last_date = int(re.search('\d{4}',table_itself[my_line_no][1]).group(0))

today= date.today()
current_date = int(str(today.year-2000)+str(today.isocalendar()[1]))

#print(last_date)
last_date = date_to_diadate(diadate_to_date(int(last_date+1)))
#print(last_date)

if(int(last_date) <= current_date):
	# now we know what's the hashtag of the new row, it is #diaphoto_bea'+last_date
	# and we know that date isn't some time in the future, the row is indeed missing
	# so it's worth to check the tag-page for this hashtag to get the oldest entry.
	tag_page_url = 'https://pod.geraspora.de/tags/diaphoto_bea'+last_date+'.json'
	tag_page_request = request.urlopen(tag_page_url)
	tag_page_text = tag_page_request.read()
	tag_page_object = json.loads(tag_page_text)
	my_post_no = len(tag_page_object)-1
	loop_the_loop = True
	if (my_post_no < 14):
		while(loop_the_loop):
			if(bool(len(tag_page_object[my_post_no]['photos'])) | bool(re.search('(!\[[^\]]*\]\([^\)]+\)|<img)',tag_page_object[my_post_no]['text']))):
				#print('Dies ist ein Start-Posting')
				loop_the_loop = False
				table_row = ['', ' #diaphoto_bea'+last_date+' ',tag_page_object[my_post_no]['author']['name'],tag_page_object[my_post_no]['author']['diaspora_id'],'','']
				correct_col_width(table_row,[0,10,20,34	,3,0])
				table_itself.append(table_row)
			else:
				#print('Dies ist kein Start-Posting')
				my_post_no -= 1
	output_string = ""
	output_string += str.join("",pre_text)
	for i in table_itself:
		output_string += str.join('|',i)
	output_string += "\n"	
	output_string += str.join("\n",post_text)
	stoeckchenliste_file = open('Stöckenliste.md','w')
	stoeckchenliste_file.write(output_string)
	stoeckchenliste_file.close()
	git_process = subprocess.run(['git','add','.'])
	git_process = subprocess.run(['git','commit','--author=Baton Bot <deusfigendi@github.com>','-m','autoupdated Stöchenliste for #diaphoto_bea'+str(last_date)])
	git_process = subprocess.run(['git','push'])
	
