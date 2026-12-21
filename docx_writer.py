"""Générateur .docx minimal (zipfile + XML), sans dépendance native.

Choisi à la place de python-docx/lxml pour que le build Android soit fiable :
aucune recette C à compiler, le même code tourne sur PC et sur téléphone.
"""
import re
import zipfile
from xml.sax.saxutils import escape

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
EMU_CM = 360000


def _txt(s):
    return escape(_CTRL.sub("", s))


def _runs(texte, b=False, i=False, u=False, size=None, font=None, color=None, caps=False):
    """Convertit un texte avec marqueurs **gras** et __italique__ en runs Word."""
    out = []
    gras, ital = b, i
    for seg in re.split(r"(\*\*|__)", texte):
        if seg == "**":
            gras = not gras
            continue
        if seg == "__":
            ital = not ital
            continue
        if not seg:
            continue
        rpr = ""
        if font:
            rpr += f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>'
        if gras:
            rpr += "<w:b/><w:bCs/>"
        if ital:
            rpr += "<w:i/><w:iCs/>"
        if caps:
            rpr += "<w:caps/>"
        if color:
            rpr += f'<w:color w:val="{color}"/>'
        if size:
            rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        if u:
            rpr += '<w:u w:val="single"/>'
        rpr = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        for piece in re.split(r"(\t|\n)", seg):
            if piece == "\t":
                out.append(f"<w:r>{rpr}<w:tab/></w:r>")
            elif piece == "\n":
                out.append(f"<w:r>{rpr}<w:br/></w:r>")
            elif piece:
                out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{_txt(piece)}</w:t></w:r>')
    return "".join(out)


def p(texte="", align=None, b=False, i=False, u=False, size=None, font=None, color=None,
      before=0, after=0, line=None, left=0, right=0, first=0, keep_next=False,
      num=None, tabs=None, border_bottom=False, page_break_before=False, caps=False):
    """Paragraphe. align: left|center|right|both. tabs: [(pos, 'right'|'left', 'dot'|None)]."""
    ppr = ""
    if keep_next:
        ppr += "<w:keepNext/>"
    if page_break_before:
        ppr += "<w:pageBreakBefore/>"
    if num is not None:
        ppr += f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>'
    if border_bottom:
        ppr += '<w:pBdr><w:bottom w:val="single" w:sz="8" w:space="1" w:color="000000"/></w:pBdr>'
    if tabs:
        t = ""
        for pos, al, lead in tabs:
            ld = f' w:leader="{lead}"' if lead else ""
            t += f'<w:tab w:val="{al}"{ld} w:pos="{pos}"/>'
        ppr += f"<w:tabs>{t}</w:tabs>"
    sp = f'<w:spacing w:before="{before}" w:after="{after}"'
    if line:
        sp += f' w:line="{line}" w:lineRule="auto"'
    ppr += sp + "/>"
    if left or right or first:
        ind = f'<w:ind w:left="{left}" w:right="{right}"'
        ind += f' w:firstLine="{first}"' if first > 0 else (f' w:hanging="{-first}"' if first < 0 else "")
        ppr += ind + "/>"
    if align:
        ppr += f'<w:jc w:val="{align}"/>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{_runs(texte, b, i, u, size, font, color, caps)}</w:p>"


def p_xml(contenu_runs, align=None, before=0, after=0):
    ppr = f'<w:spacing w:before="{before}" w:after="{after}"/>'
    if align:
        ppr += f'<w:jc w:val="{align}"/>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{contenu_runs}</w:p>"


def saut_page():
    return '<w:p><w:pPr><w:spacing w:before="0" w:after="0"/></w:pPr><w:r><w:br w:type="page"/></w:r></w:p>'


def tc(largeur, contenu, valign="top", fond=None, marges=None, span=None):
    if not contenu.rstrip().endswith("</w:p>"):
        contenu += "<w:p/>"
    pr = f'<w:tcW w:w="{largeur}" w:type="dxa"/>'
    if span:
        pr += f'<w:gridSpan w:val="{span}"/>'
    if fond:
        pr += f'<w:shd w:val="clear" w:color="auto" w:fill="{fond}"/>'
    if marges is not None:
        pr += ('<w:tcMar>' + "".join(
            f'<w:{k} w:w="{v}" w:type="dxa"/>' for k, v in
            (("top", marges[0]), ("left", marges[1]), ("bottom", marges[2]), ("right", marges[3]))) + '</w:tcMar>')
    pr += f'<w:vAlign w:val="{valign}"/>'
    return f"<w:tc><w:tcPr>{pr}</w:tcPr>{contenu}</w:tc>"


def tableau(largeurs, lignes, align=None, hauteur_ligne=None):
    """lignes : liste de listes de cellules (xml <w:tc>). Sans bordures."""
    total = sum(largeurs)
    jc = f'<w:jc w:val="{align}"/>' if align else ""
    xml = (f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/>{jc}'
           '<w:tblBorders><w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/>'
           '<w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders>'
           '<w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="60" w:type="dxa"/>'
           '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="60" w:type="dxa"/></w:tblCellMar>'
           '</w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in largeurs) + "</w:tblGrid>")
    for cellules in lignes:
        trpr = f'<w:trPr><w:cantSplit/><w:trHeight w:val="{hauteur_ligne}" w:hRule="exact"/></w:trPr>' if hauteur_ligne else "<w:trPr><w:cantSplit/></w:trPr>"
        xml += f"<w:tr>{trpr}{''.join(cellules)}</w:tr>"
    return xml + "</w:tbl>"


class Docx:
    def __init__(self, page):
        self.page = page
        self.corps = []
        self.medias = []  # (nom_fichier, octets, rid)
        self._img = 0

    def ajouter(self, xml):
        self.corps.append(xml)

    def image(self, octets, ext, largeur_cm, hauteur_cm, nom="image"):
        """Retourne le XML d'un run contenant l'image en ligne."""
        self._img += 1
        rid = f"rIdImg{self._img}"
        fichier = f"image{self._img}.{ext}"
        self.medias.append((fichier, octets, rid))
        cx, cy = int(largeur_cm * EMU_CM), int(hauteur_cm * EMU_CM)
        return (
            '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{self._img}" name="{nom}{self._img}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{self._img}" name="{fichier}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    # ------------------------------------------------------------ parties fixes
    def _document(self):
        pg = self.page
        sect = (f'<w:sectPr><w:pgSz w:w="{pg["largeur"]}" w:h="{pg["hauteur"]}"/>'
                f'<w:pgMar w:top="{pg["haut"]}" w:right="{pg["droite"]}" w:bottom="{pg["bas"]}" '
                f'w:left="{pg["gauche"]}" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<w:document {NS}><w:body>{"".join(self.corps)}{sect}</w:body></w:document>')

    _STYLES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
               '<w:docDefaults><w:rPrDefault><w:rPr>'
               '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'
               '<w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="fr-FR" w:eastAsia="fr-FR" w:bidi="ar-SA"/>'
               '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
               '</w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
               '</w:styles>')

    _NUMBERING = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                  '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                  '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
                  '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/>'
                  '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>'
                  '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/></w:rPr></w:lvl>'
                  '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')

    def enregistrer(self, chemin):
        ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
              '<Default Extension="xml" ContentType="application/xml"/>'
              '<Default Extension="png" ContentType="image/png"/>'
              '<Default Extension="jpg" ContentType="image/jpeg"/>'
              '<Default Extension="jpeg" ContentType="image/jpeg"/>'
              '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
              '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
              '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
              '</Types>')
        rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>')
        drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rIdSt" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                 '<Relationship Id="rIdNum" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
                 + "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{nom}"/>'
                           for nom, _, rid in self.medias) + '</Relationships>')
        with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ct)
            z.writestr("_rels/.rels", rels)
            z.writestr("word/document.xml", self._document())
            z.writestr("word/styles.xml", self._STYLES)
            z.writestr("word/numbering.xml", self._NUMBERING)
            z.writestr("word/_rels/document.xml.rels", drels)
            for nom, octets, _ in self.medias:
                z.writestr(f"word/media/{nom}", octets)
        return chemin
