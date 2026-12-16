"""Deterministic export and parser-level validation for saved artifact revisions."""
from io import BytesIO
from itertools import batched
from pathlib import Path
import re
import textwrap
from unicodedata import normalize
from xml.sax.saxutils import escape

from .artifact_content import Content, Format, ListBlock, Provenance, TableBlock, TextBlock

MIME = {
    'pdf':'application/pdf',
    'docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'pptx':'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'md':'text/markdown; charset=utf-8',
    'txt':'text/plain; charset=utf-8',
}
MAX_EXPORT = 6 * 1024 * 1024
FONT = Path(__file__).resolve().parents[2] / 'frontend' / 'public' / 'fonts' / 'inter.ttf'


def filename(title: str, format: Format):
    stem = re.sub(r'[^\w -]', '_', normalize('NFKC',title)).strip(' ._-')[:72].rstrip(' .')
    if not stem or re.fullmatch(r'CON|PRN|AUX|NUL|(?:COM|LPT)[0-9¹²³]',stem,re.I):
        stem = f'ACTOVYN-{stem}' if stem else 'ACTOVYN-artifact'
    return f'{stem}.{format}'


def plain_cell(value):
    return '' if value is None else str(value)


def block_lines(block):
    if isinstance(block, TextBlock):
        yield from block.text.splitlines()
    elif isinstance(block, ListBlock):
        for index,item in enumerate(block.items,1):
            prefix = f'{index}. ' if block.kind=='numbered' else '• '
            yield prefix+item
    else:
        yield ' | '.join(block.headers)
        yield from (' | '.join(map(plain_cell,row)) for row in block.rows)


def source_lines(provenance):
    for item in provenance.references:
        yield f'{item.name} (version {item.version}, evidence {item.evidence_id})'
    if provenance.research:
        research=provenance.research
        yield f'ACTOVYN intent routing experiment v{research.version}'
        yield f'Dataset SHA-256 {research.dataset_sha256}'
        yield f'Model SHA-256 {research.model_sha256}'
        yield f'Evaluation SHA-256 {research.evaluation_sha256}'


def document_groups(content,provenance):
    for section in content.sections:
        yield section.title,list(line for block in section.blocks for line in block_lines(block))
    if provenance.references or provenance.research:
        yield 'Source evidence',list(source_lines(provenance))


def text_export(content,provenance,markdown):
    def literal(value):
        if not markdown:
            return value
        return (value.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
                .replace('\\','\\\\').replace('[','\\[').replace(']','\\]'))
    lines = [('# ' if markdown else '')+literal(content.title),'']
    for section in content.sections:
        lines.extend([('## ' if markdown else '')+literal(section.title),''])
        for block in section.blocks:
            if markdown and isinstance(block,TableBlock):
                def cell(value):
                    return literal(plain_cell(value)).replace('|','\\|').replace('\n',' ')
                lines.append('| '+' | '.join(map(cell,block.headers))+' |')
                lines.append('| '+' | '.join('---' for _ in block.headers)+' |')
                lines.extend('| '+' | '.join(map(cell,row))+' |' for row in block.rows)
            elif markdown and isinstance(block,TextBlock) and block.kind=='code':
                fence = '`' * max(3,1+max(map(len,re.findall(r'`+',block.text)),default=0))
                lines.extend([fence,block.text,fence])
            elif markdown and isinstance(block,ListBlock):
                lines.extend(f'{index}.'+' '+literal(item) if block.kind=='numbered' else '- '+literal(item)
                             for index,item in enumerate(block.items,1))
            else:
                if markdown and isinstance(block,TextBlock) and block.kind=='heading':
                    lines.append('### '+literal(block.text))
                else:
                    lines.extend(map(literal,block_lines(block)))
            lines.append('')
    if provenance.references or provenance.research:
        lines.append('## Source evidence' if markdown else 'Source evidence')
        lines.extend(map(literal,source_lines(provenance)))
    return '\n'.join(lines).encode('utf-8')


def pdf_export(output, content, provenance):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    font = TTFont('ActovynInter',str(FONT))
    supported = font.face.charToGlyph
    groups = list(document_groups(content,provenance))
    used = {char for value in [content.title,*(title for title,_ in groups),*(line for _,body in groups for line in body)]
            for char in value if not char.isspace()}
    if any(ord(char) not in supported or '\u0900'<=char<='\u0dff' for char in used):
        raise ValueError('PDF typography cannot render some characters in this revision. Use DOCX or a UTF-8 export.')
    pdfmetrics.registerFont(font)
    details={'fontName':'ActovynInter','textColor':colors.HexColor('#172B42')}
    title=ParagraphStyle('Title',fontSize=24,leading=30,spaceAfter=17,keepWithNext=True,**details)
    heading=ParagraphStyle('Heading',fontSize=15,leading=20,spaceBefore=12,spaceAfter=7,keepWithNext=True,**details)
    body=ParagraphStyle('Body',fontSize=10,leading=15,spaceAfter=7,**details)
    cell=ParagraphStyle('Cell',fontSize=9,leading=12,**details)
    numeric=ParagraphStyle('Numeric cell',parent=cell,alignment=2)
    header=ParagraphStyle('Column header',parent=cell,textColor=colors.white)
    document=SimpleDocTemplate(output,pagesize=(595,842),leftMargin=43,rightMargin=43,topMargin=46,bottomMargin=48,
                               title=content.title,author='ACTOVYN',invariant=True,pageCompression=1)

    def paragraph(value, style):
        return Paragraph(escape(value.expandtabs(4)).replace('\n','<br/>'),style)

    story=[paragraph(content.title,title)]
    for section in content.sections:
        story.append(paragraph(section.title,heading))
        for block in section.blocks:
            if isinstance(block,TableBlock):
                rows=[[paragraph(name,header) for name in block.headers]]
                rows.extend([paragraph(plain_cell(value),numeric if type(value) in (int,float) else cell)
                             for value in row] for row in block.rows)
                limits=[min(34,max(9,len(name),*(len(plain_cell(row[index])) for row in block.rows)))
                        for index,name in enumerate(block.headers)]
                available=document.width-12
                base=available/len(limits)*.55
                widths=[base+available*.45*limit/sum(limits) for limit in limits]
                table=LongTable(rows,colWidths=widths,
                                repeatRows=1,splitInRow=1,hAlign='LEFT')
                table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#233E56')),
                    ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EEF4F8')]),
                    ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#CFDBE5'))]))
                story.extend((table,Spacer(1,10)))
            else:
                story.extend(paragraph(value,heading if isinstance(block,TextBlock) and block.kind=='heading' else body)
                             for value in block_lines(block))
    evidence=list(source_lines(provenance))
    if evidence:
        story.append(paragraph('Source evidence',heading))
        story.extend(paragraph(line,body) for line in evidence)

    def footer(page,doc):
        page.saveState()
        page.setStrokeColor(colors.HexColor('#CFDBE5'))
        page.line(48,36,547,36)
        page.setFont('ActovynInter',8)
        page.drawString(48,22,'ACTOVYN')
        page.drawRightString(547,22,f'Page {doc.page}')
        page.restoreState()

    document.build(story,onFirstPage=footer,onLaterPages=footer)


def word_export(output,content,provenance):
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.shared import Inches

    document = Document()
    for section in document.sections:
        section.top_margin=Inches(.72)
        section.bottom_margin=Inches(.66)
    document.add_heading(content.title,0)
    for section in content.sections:
        document.add_heading(section.title,1)
        for block in section.blocks:
            if isinstance(block, TableBlock):
                table = document.add_table(rows=0,cols=len(block.headers))
                table.style = 'Table Grid'
                for row in [block.headers,*block.rows]:
                    for cell,value in zip(table.add_row().cells,row):
                        cell.text = plain_cell(value)
                table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
                for cell in table.rows[0].cells:
                    for run in cell.paragraphs[0].runs:
                        run.bold=True
            elif isinstance(block, ListBlock):
                style = 'List Number' if block.kind=='numbered' else 'List Bullet'
                for item in block.items:
                    document.add_paragraph(item,style=style)
            elif block.kind=='heading':
                document.add_heading(block.text,2)
            else:
                paragraph = document.add_paragraph()
                run = paragraph.add_run(block.text)
                if block.kind=='code':
                    run.font.name = 'Consolas'
    if provenance.references or provenance.research:
        document.add_heading('Source evidence',1)
        for source in source_lines(provenance):
            document.add_paragraph(source)
    document.save(output)


def presentation_export(output,content,provenance):
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.dml.color import RGBColor
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches, Pt

    slides=Presentation()
    slides.slide_width,slides.slide_height=Inches(13.333),Inches(7.5)

    def slide(title,body):
        if len(slides.slides)>=85:
            raise ValueError('This revision would require more than 85 slides.')
        current=slides.slides.add_slide(slides.slide_layouts[6])
        fill=current.background.fill
        fill.solid()
        fill.fore_color.rgb=RGBColor.from_string('10151E')
        for x,y,width,height,lines,size,color in (
            (.7,.65,12,1.33,textwrap.wrap(title,width=65),27,'92E5F2'),
            (.7,2.1,12,4.83,body,17,'F2F5FA'),
        ):
            if not lines:
                continue
            frame=current.shapes.add_textbox(Inches(x),Inches(y),Inches(width),Inches(height)).text_frame
            frame.word_wrap=True
            for index,value in enumerate(lines):
                paragraph=frame.paragraphs[0] if index==0 else frame.add_paragraph()
                paragraph.text=value
                paragraph.font.size=Pt(size)
                paragraph.font.color.rgb=RGBColor.from_string(color)
                paragraph.space_after=Pt(4)
        return current

    def prose(title,body):
        display=[item for value in body for item in (textwrap.wrap(value,width=66) or [''])]
        for page,lines in enumerate(batched(display,10),1):
            slide(title if page==1 else f'{title} ({page})',lines)

    def native_table(title,block):
        columns=len(block.headers)
        font_size=13 if columns<=5 else 10
        char_width=max(13,int(142/columns))

        def wraps(value):
            return [line for raw in plain_cell(value).splitlines() or [''] for line in (textwrap.wrap(raw,char_width) or [''])]

        headers=['\n'.join(wraps(name)) for name in block.headers]
        rows=[]
        for row in block.rows:
            lines=[wraps(value) for value in row]
            for offset in range(0,max(map(len,lines)),6):
                rows.append(['\n'.join(values[offset:offset+6]) for values in lines])
        for number,subset in enumerate(batched(rows or [['']*columns],3),1):
            current=slide(f'{title} · Table' + (f' ({number})' if number>1 else ''),[])
            table=current.shapes.add_table(len(subset)+1,columns,Inches(.7),Inches(2.05),Inches(11.93),Inches(4.55)).table
            for row_index,values in enumerate([headers,*subset]):
                max_lines=max(value.count('\n')+1 for value in values)
                table.rows[row_index].height=Inches(min(1.38,.18+max_lines*.19))
                for column,value in enumerate(values):
                    cell=table.cell(row_index,column)
                    cell.text=value
                    cell.margin_top=cell.margin_bottom=Pt(3)
                    cell.margin_left=cell.margin_right=Pt(5)
                    cell.fill.solid()
                    cell.fill.fore_color.rgb=RGBColor.from_string('233E56' if row_index==0 else '162637' if row_index%2 else '1C3042')
                    for paragraph in cell.text_frame.paragraphs:
                        paragraph.font.size=Pt(font_size)
                        paragraph.font.bold=row_index==0
                        paragraph.font.color.rgb=RGBColor.from_string('F2F5FA')

    slide(content.title,[])
    for section in content.sections:
        body=[]
        for block in section.blocks:
            if isinstance(block,TableBlock):
                if body:
                    prose(section.title,body)
                    body.clear()
                native_table(section.title,block)
                samples=benchmark_samples(block) if provenance.research else []
                if samples:
                    chart_data=CategoryChartData()
                    chart_data.categories=[sample[0] for sample in samples]
                    chart_data.add_series('Accuracy',[sample[1] for sample in samples])
                    chart_data.add_series('Macro F1',[sample[2] for sample in samples])
                    chart=slide('Frozen evaluation · Comparison',[]).shapes.add_chart(
                        XL_CHART_TYPE.BAR_CLUSTERED,Inches(1.0),Inches(1.9),Inches(11.25),Inches(4.95),chart_data).chart
                    chart.has_legend=True
                    chart.value_axis.minimum_scale=0
                    chart.value_axis.maximum_scale=1
            else:
                body.extend(block_lines(block))
        if body:
            prose(section.title,body)
    if provenance.references or provenance.research:
        prose('Source evidence',list(source_lines(provenance)))
    slides.save(output)


def benchmark_samples(block):
    if block.headers[:3]!=['Candidate','Accuracy','Macro F1'] or not 2<=len(block.rows)<=12:
        return []
    if not all(isinstance(row[0],str) and all(type(value) in (int,float) and 0<=value<=1 for value in row[1:3])
               for row in block.rows):
        return []
    return [row[:3] for row in block.rows]


def workbook_export(output,content,provenance):
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference as ChartReference
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo

    workbook=Workbook()
    workbook.active.title='Overview'
    workbook.active.append([content.title])
    workbook.active['A1'].data_type='s'
    workbook.active['A1'].font=Font(bold=True,size=17,color='172B42')
    workbook.active.column_dimensions['A'].width=45
    for index,section in enumerate(content.sections,1):
        label=re.sub(r'[\\/*?:\[\]]',' ',section.title).strip(" '")
        sheet=workbook.create_sheet(f'{index:02d} {label or "Section"}'[:31])
        rows=[(section.title,)]
        table_bounds=[]
        for block in section.blocks:
            if isinstance(block,TableBlock):
                start=len(rows)+1
                rows.extend([block.headers,*block.rows])
                chart=bool(provenance.research and benchmark_samples(block))
                table_bounds.append((start,len(rows),len(block.headers),block.headers,chart))
            else:
                rows.extend((line,) for line in block_lines(block))
        for row in rows:
            sheet.append(row)
            for item in sheet[sheet.max_row]:
                if isinstance(item.value,str):
                    item.data_type='s'
        sheet.freeze_panes=f'A{table_bounds[0][0]+1}' if table_bounds else 'A2'
        for number,(start,end,count,headers,chart_requested) in enumerate(table_bounds,1):
            for column in range(1,count+1):
                item=sheet.cell(start,column)
                item.font=Font(bold=True,color='F2F5FA')
                item.fill=PatternFill('solid',fgColor='233749')
            if end>start and len({name.casefold() for name in headers})==count:
                table=Table(displayName=f'Artifact{index}Table{number}',ref=f'A{start}:{get_column_letter(count)}{end}')
                table.tableStyleInfo=TableStyleInfo(name='TableStyleMedium2',showRowStripes=True)
                sheet.add_table(table)
            if chart_requested:
                for row in sheet.iter_rows(min_row=start+1,max_row=end,min_col=2,max_col=3):
                    for item in row:
                        item.number_format='0.0%'
                chart=BarChart()
                chart.title='Frozen intent evaluation'
                chart.y_axis.scaling.min=0
                chart.y_axis.scaling.max=1
                chart.add_data(ChartReference(sheet,min_col=2,max_col=3,min_row=start,max_row=end),titles_from_data=True)
                chart.set_categories(ChartReference(sheet,min_col=1,min_row=start+1,max_row=end))
                sheet.add_chart(chart,f'{get_column_letter(count+2)}{start}')
        for cell in sheet[1]:
            cell.font=Font(bold=True,color='F2F5FA')
            cell.fill=PatternFill('solid',fgColor='233749')
        for index,column in enumerate(sheet.columns,1):
            values=[item for item in column if item.value is not None]
            width=max((len(str(item.value)) for item in values),default=10)
            sheet.column_dimensions[get_column_letter(index)].width=min(54,max(16,width+3))
            for item in values:
                item.alignment=Alignment(vertical='top',wrap_text=True)
    if provenance.references or provenance.research:
        sheet=workbook.create_sheet('Source evidence')
        sheet.column_dimensions['A'].width=70
        for line in source_lines(provenance):
            sheet.append([line])
            item=sheet.cell(sheet.max_row,1)
            item.data_type='s'
            item.alignment=Alignment(vertical='top',wrap_text=True)
    workbook.save(output)

def export(content: Content, provenance: Provenance, format: Format):
    if format in ('md','txt'):
        return text_export(content,provenance,format=='md')
    output = BytesIO()
    {'pdf':pdf_export,'docx':word_export,'pptx':presentation_export,'xlsx':workbook_export}[format](output,content,provenance)
    data = output.getvalue()
    if not 0<len(data)<=MAX_EXPORT:
        raise ValueError('The generated artifact exceeds the export limit.')
    output.seek(0)
    if format=='pdf':
        from pypdf import PdfReader
        valid = len(PdfReader(output,strict=True).pages)>0
    elif format=='docx':
        from docx import Document
        valid = Document(output).paragraphs[0].text==content.title
    elif format=='pptx':
        from pptx import Presentation
        valid = len(Presentation(output).slides)>1
    else:
        from openpyxl import load_workbook
        with_workbook = load_workbook(output,read_only=True)
        try:
            valid = with_workbook['Overview']['A1'].value==content.title and len(with_workbook.sheetnames)>1
        finally:
            with_workbook.close()
    if not valid:
        raise ValueError('The generated file could not be validated.')
    return data

