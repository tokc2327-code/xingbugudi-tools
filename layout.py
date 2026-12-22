"""Keep menu and ingredient panels anchored to opposite edges."""
from dataclasses import dataclass
from PIL import Image

SIZES=((1920,1080),(2560,1440),(2560,1600))
BASE=SIZES[-1]

@dataclass(frozen=True)
class View:
    left:int
    top:int
    width:int
    height:int

    def __post_init__(self):
        if (self.width,self.height) not in SIZES:
            raise ValueError(f'不支持 {self.width}×{self.height}，请调整游戏分辨率')

    @property
    def extra(self):
        return self.width-round(2560*self.height/1600)

    def point(self,x,y):
        # All arguments are screen positions in the virtual 2560x1600 client.
        dx,dy=x-self.left,y-self.top
        if not (0<=dx<2560 and 0<=dy<1600):
            raise ValueError('点击超出游戏范围')
        offset=0 if dx<1100 else self.extra if dx>1536 else self.extra//2
        return self.left+round(dx*self.height/1600)+offset,self.top+round(dy*self.height/1600)

    def normalize(self,raw):
        if raw.size!=(self.width,self.height):
            raise ValueError('截图尺寸变化')
        if raw.size==BASE:return raw
        half=(self.width-self.extra)//2
        frame=Image.new('RGB',BASE)
        for left,out in ((0,0),(half+self.extra,1280)):
            frame.paste(raw.crop((left,0,left+half,self.height)).resize((1280,1600)),(out,0))
        # Reward popups are centered, independent of both side panels.
        frame.info['reward_frame']=raw.crop((self.extra//2,0,self.width-self.extra//2,self.height))
        return frame
